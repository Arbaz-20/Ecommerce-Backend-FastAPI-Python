import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import add_request_logging, setup_logging

# Routers
from app.modules.auth.router import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.categories.router import (
    public_router as categories_public, admin_router as categories_admin
)
from app.modules.products.router import (
    public_router as products_public, admin_router as products_admin
)
from app.modules.inventory.router import admin_router as inventory_admin
from app.modules.uploads.router import router as uploads_router
from app.modules.cart.router import router as cart_router
from app.modules.coupons.router import admin_router as coupons_admin
from app.modules.wishlist.router import router as wishlist_router
from app.modules.shipping.router import router as shipping_router
from app.modules.payments.router import router as payments_router
from app.modules.orders.router import (
    customer_router as orders_customer, admin_router as orders_admin
)
from app.modules.reviews.router import (
    public_router as reviews_public, admin_router as reviews_admin
)
from app.modules.admin.router import router as admin_router


setup_logging()

app = FastAPI(
    title=settings.APP_NAME,
    description="A modular FastAPI ecommerce backend (Service-Oriented Architecture).",
    version="1.0.0",
    debug=settings.DEBUG,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

add_request_logging(app)
register_exception_handlers(app)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=settings.UPLOAD_DIR), name="static")


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


# Public/customer routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(categories_public)
app.include_router(products_public)
app.include_router(cart_router)
app.include_router(wishlist_router)
app.include_router(shipping_router)
app.include_router(payments_router)
app.include_router(orders_customer)
app.include_router(reviews_public)

# Admin routers
app.include_router(admin_router)
app.include_router(categories_admin)
app.include_router(products_admin)
app.include_router(inventory_admin)
app.include_router(uploads_router)
app.include_router(coupons_admin)
app.include_router(orders_admin)
app.include_router(reviews_admin)
