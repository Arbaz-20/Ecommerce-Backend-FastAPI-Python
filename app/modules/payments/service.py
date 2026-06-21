import random
import uuid
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.payments.models import Payment


class MockPaymentGateway:
    def __init__(self, success_rate: float = None, seed: int | None = None):
        self.success_rate = success_rate if success_rate is not None else settings.PAYMENT_SUCCESS_RATE
        self._rng = random.Random(seed)

    def charge(self, amount: Decimal) -> dict:
        ref = f"mock_{uuid.uuid4().hex[:16]}"
        success = self._rng.random() < self.success_rate
        return {
            "provider": "mock",
            "provider_ref": ref,
            "status": "succeeded" if success else "failed",
            "amount": amount,
            "raw_response": {"simulated": True, "ref": ref},
        }


class PaymentService:
    def __init__(self, db: AsyncSession, gateway: MockPaymentGateway | None = None):
        self.db = db
        self.gateway = gateway or MockPaymentGateway()

    async def charge_order(self, order_id: int, amount: Decimal) -> Payment:
        result = self.gateway.charge(amount)
        payment = Payment(order_id=order_id, **result)
        self.db.add(payment)
        await self.db.flush()
        await self.db.refresh(payment)
        return payment
