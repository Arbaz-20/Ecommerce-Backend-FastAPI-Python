from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, PaymentRequiredError, ValidationError
from app.modules.cart.repository import CartRepository
from app.modules.cart.service import CartService
from app.modules.coupons.service import CouponService
from app.modules.inventory.service import InventoryService
from app.modules.orders.models import Order, OrderItem, OrderStatusEvent
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import CheckoutIn, StatusUpdateIn
from app.modules.payments.service import PaymentService
from app.modules.products.repository import ProductRepository, VariantRepository
from app.modules.shipping.service import ShippingService

# fixed forward-only transitions
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"paid", "cancelled", "failed"},
    "paid": {"processing", "cancelled", "refunded"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered", "refunded"},
    "delivered": {"refunded"},
    "cancelled": set(),
    "refunded": set(),
    "failed": set(),
}


class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = OrderRepository(db)
        self.cart_svc = CartService(db)
        self.coupon_svc = CouponService(db)
        self.inventory = InventoryService(db)
        self.shipping = ShippingService(db)
        self.payment = PaymentService(db)
        self.variants = VariantRepository(db)
        self.products = ProductRepository(db)
        self.cart_repo = CartRepository(db)

    async def list_mine(self, user_id: int, offset: int, limit: int):
        return await self.repo.list_for_user(user_id, offset, limit)

    async def get_for_user(self, user_id: int, order_id: int) -> Order:
        order = await self.repo.get(order_id)
        if not order or order.user_id != user_id:
            raise NotFoundError("Order", order_id)
        return order

    async def get_admin(self, order_id: int) -> Order:
        order = await self.repo.get(order_id)
        if not order:
            raise NotFoundError("Order", order_id)
        return order

    async def checkout(self, user_id: int, data: CheckoutIn) -> Order:
        cart = await self.cart_repo.get_for_user(user_id)
        if not cart or not cart.items:
            raise ValidationError("Cart is empty")

        # Reserve stock for all items
        reservations = []
        try:
            for item in cart.items:
                res = await self.inventory.reserve(item.variant_id, item.quantity)
                reservations.append(res)
        except ConflictError:
            for res in reservations:
                await self.inventory.release(res.id)
            raise

        subtotal = sum(
            (i.unit_price_snapshot * i.quantity for i in cart.items), start=Decimal("0")
        )
        discount = Decimal("0")
        coupon = None
        if cart.coupon_code:
            coupon = await self.coupon_svc.validate(cart.coupon_code, subtotal)
            discount = self.coupon_svc.calculate_discount(coupon, subtotal)

        adjusted_subtotal = subtotal - discount
        item_count = sum(i.quantity for i in cart.items)
        totals = await self.shipping.calculate(
            adjusted_subtotal, item_count, data.shipping_method_id
        )

        order = Order(
            user_id=user_id,
            status="pending",
            subtotal=subtotal,
            discount_total=discount,
            shipping_total=totals["shipping_total"],
            tax_total=totals["tax_total"],
            grand_total=totals["grand_total"],
            shipping_address=data.shipping_address.model_dump(),
            coupon_code=cart.coupon_code,
            shipping_method_id=data.shipping_method_id,
        )
        await self.repo.add(order)

        for cart_item in cart.items:
            variant = await self.variants.get(cart_item.variant_id)
            product = await self.products.get(variant.product_id)
            self.db.add(OrderItem(
                order_id=order.id,
                variant_id=cart_item.variant_id,
                product_id=variant.product_id,
                product_name_snapshot=product.name,
                variant_name_snapshot=variant.name,
                sku_snapshot=variant.sku,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price_snapshot,
                line_total=cart_item.unit_price_snapshot * cart_item.quantity,
            ))

        # link reservations to order
        for res in reservations:
            res.order_id = order.id

        self.db.add(OrderStatusEvent(
            order_id=order.id, from_status=None, to_status="pending",
            note="Order placed",
        ))
        await self.db.flush()

        # Charge payment
        payment = await self.payment.charge_order(order.id, order.grand_total)

        if payment.status == "succeeded":
            for res in reservations:
                await self.inventory.commit(res.id)
            if coupon:
                await self.coupon_svc.increment_use(coupon)
            await self._transition(order, "paid", "Payment captured")
            await self.cart_repo.clear(cart)
            return await self.repo.get(order.id)

        # failed
        for res in reservations:
            await self.inventory.release(res.id)
        await self._transition(order, "failed", "Payment failed")
        raise PaymentRequiredError(
            "Payment was declined",
            {"order_id": order.id, "payment_ref": payment.provider_ref},
        )

    async def cancel(self, user_id: int, order_id: int) -> Order:
        order = await self.get_for_user(user_id, order_id)
        if order.status not in ("pending", "paid"):
            raise ConflictError(f"Cannot cancel order in status: {order.status}")
        await self._transition(order, "cancelled", "Cancelled by customer")
        return await self.repo.get(order_id)

    async def update_status(self, order_id: int, data: StatusUpdateIn) -> Order:
        order = await self.get_admin(order_id)
        if data.status not in ALLOWED_TRANSITIONS.get(order.status, set()):
            raise ConflictError(
                f"Invalid transition: {order.status} -> {data.status}",
                {"allowed": list(ALLOWED_TRANSITIONS.get(order.status, set()))},
            )
        await self._transition(order, data.status, data.note)
        return await self.repo.get(order_id)

    async def _transition(self, order: Order, new_status: str, note: str | None) -> None:
        old = order.status
        order.status = new_status
        self.db.add(OrderStatusEvent(
            order_id=order.id, from_status=old, to_status=new_status, note=note,
        ))
        await self.db.flush()
