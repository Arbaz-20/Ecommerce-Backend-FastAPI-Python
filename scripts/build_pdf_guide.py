"""Generate the project's PDF guide at docs/guide/FastAPI-Ecommerce-Guide.pdf.

Run:
    python scripts/build_pdf_guide.py
"""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether
)


OUT = Path(__file__).resolve().parent.parent / "docs" / "guide" / "FastAPI-Ecommerce-Guide.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)


# ---------- styles ----------
base = getSampleStyleSheet()
styles = {
    "title": ParagraphStyle(
        "title", parent=base["Title"], fontSize=26, leading=32,
        spaceAfter=14, textColor=colors.HexColor("#0B5394"),
    ),
    "subtitle": ParagraphStyle(
        "subtitle", parent=base["Normal"], fontSize=13, leading=18,
        alignment=TA_CENTER, textColor=colors.HexColor("#444444"),
        spaceAfter=24,
    ),
    "h1": ParagraphStyle(
        "h1", parent=base["Heading1"], fontSize=18, leading=22,
        textColor=colors.HexColor("#0B5394"),
        spaceBefore=20, spaceAfter=10,
    ),
    "h2": ParagraphStyle(
        "h2", parent=base["Heading2"], fontSize=14, leading=18,
        textColor=colors.HexColor("#0B5394"),
        spaceBefore=14, spaceAfter=6,
    ),
    "h3": ParagraphStyle(
        "h3", parent=base["Heading3"], fontSize=11.5, leading=15,
        textColor=colors.HexColor("#333333"),
        spaceBefore=10, spaceAfter=4,
    ),
    "body": ParagraphStyle(
        "body", parent=base["Normal"], fontSize=10.5, leading=15,
        spaceAfter=6, alignment=TA_LEFT,
    ),
    "bullet": ParagraphStyle(
        "bullet", parent=base["Normal"], fontSize=10.5, leading=15,
        leftIndent=14, bulletIndent=2, spaceAfter=2,
    ),
    "code": ParagraphStyle(
        "code", parent=base["Code"], fontName="Courier", fontSize=8.5,
        leading=11, backColor=colors.HexColor("#f3f4f6"),
        borderColor=colors.HexColor("#e5e7eb"), borderWidth=0.6,
        borderPadding=6, leftIndent=0, rightIndent=0,
        spaceBefore=4, spaceAfter=10, textColor=colors.HexColor("#111827"),
    ),
    "note": ParagraphStyle(
        "note", parent=base["Normal"], fontSize=10, leading=14,
        leftIndent=10, rightIndent=10, spaceBefore=4, spaceAfter=10,
        textColor=colors.HexColor("#1f2937"), backColor=colors.HexColor("#fef9c3"),
        borderColor=colors.HexColor("#facc15"), borderWidth=0.6, borderPadding=8,
    ),
}


def P(text, style="body"):
    return Paragraph(text, styles[style])


def H1(text):
    return Paragraph(text, styles["h1"])


def H2(text):
    return Paragraph(text, styles["h2"])


def H3(text):
    return Paragraph(text, styles["h3"])


def CODE(text):
    # Replace angle brackets so reportlab doesn't try to interpret tags
    safe = (text.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;")
                 .replace("\n", "<br/>")
                 .replace(" ", "&nbsp;"))
    return Paragraph(safe, styles["code"])


def NOTE(text):
    return Paragraph("<b>Note:</b> " + text, styles["note"])


def bullets(items):
    return [Paragraph(f"• {i}", styles["bullet"]) for i in items]


def kv_table(rows, col_widths=None):
    t = Table(rows, colWidths=col_widths or [4.5 * cm, 12 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0ecff")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0B5394")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


# ---------- header / footer ----------
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawString(2 * cm, 1.2 * cm, "FastAPI Ecommerce Backend — Project Guide")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#d1d5db"))
    canvas.line(2 * cm, 1.5 * cm, A4[0] - 2 * cm, 1.5 * cm)
    canvas.restoreState()


# ---------- story ----------
story = []

# Title page
story += [
    Spacer(1, 5 * cm),
    Paragraph("FastAPI Ecommerce Backend", styles["title"]),
    Paragraph("A complete walk-through of the project — from setup to every endpoint.",
              styles["subtitle"]),
    Spacer(1, 0.6 * cm),
    Paragraph(
        "<b>Stack:</b> Python 3.11 &middot; FastAPI &middot; SQLAlchemy 2.0 async &middot; "
        "MySQL 8 &middot; Alembic &middot; Celery + Redis &middot; Pydantic v2",
        styles["body"],
    ),
    Paragraph("<b>Architecture:</b> Service-Oriented Architecture (modular monolith)",
              styles["body"]),
    Spacer(1, 1 * cm),
    Paragraph("Version 1.0 &nbsp;&middot;&nbsp; 2026-06-21", styles["body"]),
    PageBreak(),
]

# Table of contents (manual, since we control the structure)
story += [
    H1("Table of contents"),
    P("1. Project overview"),
    P("2. Tech stack"),
    P("3. Prerequisites"),
    P("4. Quick start with Docker"),
    P("5. Local setup without Docker"),
    P("6. Configuration"),
    P("7. Project layout"),
    P("8. Seed data and accounts"),
    P("9. Architecture deep dive"),
    P("10. The checkout flow"),
    P("11. Module-by-module tour"),
    P("12. End-to-end walkthrough with curl"),
    P("13. Using the Postman collection"),
    P("14. Running tests"),
    P("15. Background workers (Celery)"),
    P("16. Database migrations"),
    P("17. Error model"),
    P("18. Troubleshooting"),
    P("19. What is intentionally not included"),
    PageBreak(),
]

# 1. Overview
story += [
    H1("1. Project overview"),
    P("This project is a complete ecommerce REST API. It is built as a single "
      "FastAPI application organised into 14 self-contained domain modules. "
      "Each module owns its data, its endpoints, and its business logic, and "
      "communicates with other modules only through service-layer interfaces. "
      "That gives you the clean boundaries of a microservice system without the "
      "operational overhead of separate processes."),
    H2("What it can do"),
    *bullets([
        "Register, authenticate, and refresh customer / admin sessions with JWT.",
        "Manage a nested catalog of categories, products, variants, and images.",
        "Hold and release stock during checkout to prevent overselling.",
        "Maintain a shopping cart with coupon support per user.",
        "Quote shipping and tax for the current cart.",
        "Run a full checkout flow against a mock payment gateway.",
        "Track orders through a validated status lifecycle.",
        "Accept purchase-verified product reviews and update aggregated ratings.",
        "Provide admin endpoints for catalog, inventory, coupons, orders, and reports.",
        "Run background tasks (order emails, stock-reservation sweep) via Celery + Redis.",
    ]),
    H2("Who it is for"),
    P("Use it as a reference architecture for a Python ecommerce backend, as a "
      "teaching project for SOA layering inside a monolith, or as a starting point "
      "for a real shop where you swap the mock payment / email infrastructure for "
      "real providers."),
    PageBreak(),
]

# 2. Tech stack
story += [
    H1("2. Tech stack"),
    kv_table([
        ["Concern", "Choice"],
        ["Language", "Python 3.11+"],
        ["Web framework", "FastAPI"],
        ["ASGI server", "Uvicorn"],
        ["ORM", "SQLAlchemy 2.0 (async) + aiomysql"],
        ["Database", "MySQL 8"],
        ["Migrations", "Alembic"],
        ["Validation", "Pydantic v2"],
        ["Auth", "python-jose (JWT) + passlib[bcrypt]"],
        ["Async tasks", "Celery 5 + Redis 7"],
        ["File storage", "Local filesystem (uploads/, served via /static/)"],
        ["Tests", "pytest + httpx + pytest-asyncio"],
        ["Local dev", "Docker Compose (mysql, redis, api, worker)"],
    ]),
    Spacer(1, 0.4 * cm),
    H1("3. Prerequisites"),
    P("Two paths are supported:"),
    *bullets([
        "<b>Docker:</b> Docker Desktop or Docker Engine with the docker compose plugin. "
        "You do not need MySQL or Redis installed locally.",
        "<b>Local:</b> Python 3.11 or newer, plus a running MySQL 8 and Redis 7.",
    ]),
    NOTE("Docker is the recommended path for first-time setup — it boots the entire "
         "stack with one command and avoids version drift."),
    PageBreak(),
]

# 4. Docker quick start
story += [
    H1("4. Quick start with Docker"),
    P("Run these from the project root. After step 5, the API is live and seeded."),
    H3("Step 1 — copy the env file"),
    CODE("cp .env.example .env"),
    H3("Step 2 — start the stack"),
    CODE("docker compose up -d"),
    P("This brings up four services: mysql, redis, api (FastAPI on port 8000), and "
      "worker (Celery worker + beat). Healthchecks ensure the API only starts after "
      "MySQL accepts connections."),
    H3("Step 3 — create the schema"),
    CODE("docker compose exec api alembic upgrade head"),
    H3("Step 4 — seed sample data"),
    CODE("docker compose exec api python scripts/seed.py"),
    P("Loads two customer accounts, one admin, five categories (two nested), about "
      "ten products with variants and stock, two shipping methods, and a coupon."),
    H3("Step 5 — open the docs"),
    P("Browse to <font color='#0B5394'>http://localhost:8000/docs</font> for the "
      "auto-generated OpenAPI explorer. Every endpoint is listed there."),
    H3("Tearing down"),
    CODE("docker compose down            # stops containers, keeps volumes\n"
         "docker compose down -v         # also wipes mysql + uploads volumes"),
    PageBreak(),
]

# 5. Local setup
story += [
    H1("5. Local setup without Docker"),
    P("Useful when you want a debugger attached to your IDE."),
    CODE("python -m venv .venv\n"
         "source .venv/bin/activate          # Windows: .venv\\Scripts\\activate\n"
         "pip install -r requirements.txt"),
    P("Make sure MySQL 8 and Redis 7 are running locally. Adjust .env so "
      "DB_HOST=127.0.0.1 (not 'mysql') and the Redis URLs point to "
      "redis://localhost:6379."),
    CODE("mysql -uroot -prootpass -e \"CREATE DATABASE IF NOT EXISTS ecommerce;\"\n"
         "export PYTHONPATH=.\n"
         "alembic upgrade head\n"
         "python scripts/seed.py\n"
         "uvicorn app.main:app --reload"),
    P("In another shell, start the Celery worker (it also runs beat for the "
      "stock-reservation sweep):"),
    CODE("celery -A app.workers.celery_app worker --beat -l info"),
    PageBreak(),
]

# 6. Configuration
story += [
    H1("6. Configuration"),
    P("All settings are read from environment variables (Pydantic Settings, loaded "
      "from .env). Defaults are designed for the Docker setup."),
    kv_table([
        ["Variable", "Purpose"],
        ["SECRET_KEY", "JWT signing secret. CHANGE this in production."],
        ["ACCESS_TOKEN_EXPIRE_MINUTES", "Access-token lifetime (default 15)."],
        ["REFRESH_TOKEN_EXPIRE_DAYS", "Refresh-token lifetime (default 7)."],
        ["DB_HOST / DB_PORT / DB_USER / DB_PASSWORD / DB_NAME", "Primary database."],
        ["DB_NAME_TEST", "Test database (default ecommerce_test)."],
        ["REDIS_URL", "App cache (reserved for future use)."],
        ["CELERY_BROKER_URL", "Celery broker (Redis)."],
        ["CELERY_RESULT_BACKEND", "Celery results (Redis)."],
        ["UPLOAD_DIR", "Filesystem path for uploads."],
        ["MAX_UPLOAD_SIZE_MB", "Single-file upload limit (default 5)."],
        ["SHIPPING_TAX_RATE", "Flat tax rate applied at checkout (default 0.08)."],
        ["PAYMENT_SUCCESS_RATE", "Mock gateway success probability (default 0.9)."],
    ]),
    PageBreak(),
]

# 7. Project layout
story += [
    H1("7. Project layout"),
    CODE(
        "FastAPI Ecommerce Backend/\n"
        "├── app/\n"
        "│   ├── core/                 config, db, security, deps, exceptions, logging, pagination\n"
        "│   ├── modules/\n"
        "│   │   ├── auth/             register / login / refresh / logout\n"
        "│   │   ├── users/            profile, addresses, refresh_tokens\n"
        "│   │   ├── categories/       nested categories\n"
        "│   │   ├── products/         products, variants, images\n"
        "│   │   ├── inventory/        stock + reservations\n"
        "│   │   ├── uploads/          image upload\n"
        "│   │   ├── cart/             cart, items, coupon attach\n"
        "│   │   ├── coupons/          coupon admin + validation\n"
        "│   │   ├── wishlist/\n"
        "│   │   ├── orders/           checkout + lifecycle\n"
        "│   │   ├── payments/         mock gateway\n"
        "│   │   ├── shipping/         methods + tax calc\n"
        "│   │   ├── reviews/          purchase-verified reviews\n"
        "│   │   └── admin/            dashboard + reports\n"
        "│   ├── workers/              Celery app + tasks\n"
        "│   └── main.py               FastAPI app, middlewares, routers\n"
        "├── migrations/               Alembic\n"
        "├── postman/                  Postman collection + environment\n"
        "├── scripts/seed.py           sample data\n"
        "├── tests/                    pytest suite\n"
        "├── docs/                     spec + this PDF guide\n"
        "├── docker-compose.yml\n"
        "├── Dockerfile\n"
        "├── alembic.ini\n"
        "├── pytest.ini\n"
        "├── requirements.txt\n"
        "├── .env.example\n"
        "└── README.md\n"
    ),
    P("Inside every module directory:"),
    CODE("router.py     # APIRouter, Pydantic in/out at the HTTP boundary\n"
         "service.py    # business logic + cross-module orchestration\n"
         "repository.py # SQLAlchemy queries\n"
         "models.py     # ORM tables\n"
         "schemas.py    # Pydantic in/out\n"
         "exceptions.py # module-specific exceptions (optional)"),
    PageBreak(),
]

# 8. Seed data
story += [
    H1("8. Seed data and accounts"),
    P("scripts/seed.py is idempotent — re-running it skips rows that already exist. "
      "It loads enough data to demonstrate every flow end to end."),
    H3("Accounts"),
    kv_table([
        ["Role", "Email / Password"],
        ["Admin", "admin@shop.local / admin123"],
        ["Customer", "alice@example.com / password"],
        ["Customer", "bob@example.com / password"],
    ]),
    H3("Categories"),
    P("Five top-level: Electronics, Clothing, Home, Books, Sports. "
      "Two nested under Electronics: Phones, Laptops."),
    H3("Products"),
    P("About ten sample products, each with one to three variants, stock seeded "
      "per variant, and a sample image URL."),
    H3("Shipping & coupons"),
    P("Two shipping methods are seeded (standard, express) and a single active "
      "coupon (WELCOME10 — 10% off, minimum subtotal 50)."),
    PageBreak(),
]

# 9. Architecture
story += [
    H1("9. Architecture deep dive"),
    H2("9.1 Layering"),
    P("Each module follows the same four-layer stack:"),
    CODE(
        "┌────────────────────────────────────────────────────────┐\n"
        "│ Router       Pydantic in/out, FastAPI dependencies      │\n"
        "├────────────────────────────────────────────────────────┤\n"
        "│ Service      Use cases + cross-module orchestration     │\n"
        "├────────────────────────────────────────────────────────┤\n"
        "│ Repository   SQLAlchemy queries only                    │\n"
        "├────────────────────────────────────────────────────────┤\n"
        "│ Model        ORM tables                                 │\n"
        "└────────────────────────────────────────────────────────┘\n"
    ),
    P("Rules the code follows consistently:"),
    *bullets([
        "Routers never touch the DB directly. They shape requests and responses and call a service.",
        "Cross-module reads and writes go through <i>another module's service</i> — never another module's repository or model.",
        "Repositories do not know about other modules. They take primitives or ORM objects and return ORM objects.",
        "Pydantic schemas live at the router boundary. Inside services, ORM models are passed around.",
    ]),
    H2("9.2 Transactions"),
    P("Routers commit once on the way out. Services use <font face='Courier'>await db.flush()</font> "
      "to get generated IDs and load relationships within the same transaction. Multi-step "
      "flows like checkout span one large transaction up to (but not including) the "
      "payment call, with post-payment actions in a follow-up transaction."),
    H2("9.3 Inventory safety"),
    P("All inventory mutations use <font face='Courier'>SELECT ... FOR UPDATE</font> to "
      "serialise concurrent checkouts of the same variant. Reservations have a 10-minute "
      "TTL by default; a Celery beat task runs every minute and releases stuck holds."),
    H2("9.4 Money"),
    P("All money columns are DECIMAL(10,2). All money in Python is Decimal. No floats are "
      "used anywhere in pricing."),
    PageBreak(),
]

# 10. Checkout flow
story += [
    H1("10. The checkout flow"),
    P("Checkout is the most interesting flow because it orchestrates six modules."),
    CODE(
        "POST /checkout\n"
        " │\n"
        " ├─► CartService.get → items\n"
        " ├─► For each item: InventoryService.reserve(variant_id, qty, ttl=10min)\n"
        " │       on any failure: release prior reservations, return 409\n"
        " ├─► CouponService.validate(cart.coupon, subtotal)        [if any]\n"
        " ├─► ShippingService.calculate(subtotal, item_count, method) → totals\n"
        " ├─► OrderService.create(cart, totals)                    [status=pending]\n"
        " ├─► PaymentService.charge(order)                         ◄── mock gateway\n"
        " │\n"
        " │   ┌─── SUCCEEDED ────────────────┐    ┌─── FAILED ───────────────┐\n"
        " │   │ InventoryService.commit_all  │    │ InventoryService.release_all│\n"
        " │   │ CouponService.increment_use  │    │ OrderService.mark_failed   │\n"
        " │   │ OrderService.mark_paid       │    │ raise 402 PaymentRequired  │\n"
        " │   │ CartService.clear            │    └────────────────────────────┘\n"
        " │   │ enqueue confirmation email   │\n"
        " │   └──────────────────────────────┘\n"
    ),
    P("If reserving stock fails partway, the service rolls back every reservation it "
      "had taken before raising. The order is never created in that case."),
    PageBreak(),
]

# 11. Module-by-module
story += [
    H1("11. Module-by-module tour"),
    P("Each module owns its URL prefix, models, and business logic. Customer-facing "
      "routes are at the root; admin routes are under /admin/*."),
]

modules_table_rows = [
    ["Module", "Public", "Admin"],
    ["auth", "/auth/register, /auth/login, /auth/refresh, /auth/logout", "—"],
    ["users", "/users/me, /users/me/addresses/*", "—"],
    ["categories", "/categories, /categories/{slug}", "/admin/categories/*"],
    ["products", "/products, /products/{slug}", "/admin/products/* (variants & images)"],
    ["inventory", "—", "/admin/inventory/*"],
    ["uploads", "—", "/uploads/images"],
    ["cart", "/cart, /cart/items/*, /cart/apply-coupon", "—"],
    ["coupons", "—", "/admin/coupons/*"],
    ["wishlist", "/wishlist, /wishlist/{product_id}", "—"],
    ["orders", "/checkout, /orders, /orders/{id}, /orders/{id}/cancel", "/admin/orders/*"],
    ["payments", "/payments/webhook (stub)", "—"],
    ["shipping", "/shipping/methods, /shipping/quote", "—"],
    ["reviews", "/products/{id}/reviews, /reviews/{id}", "/admin/reviews/{id}/approve|reject"],
    ["admin", "—", "/admin/dashboard, /admin/reports/*"],
]
mt = Table(modules_table_rows, colWidths=[2.5 * cm, 7.5 * cm, 6.5 * cm])
mt.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0ecff")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0B5394")),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
    ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
story += [mt, Spacer(1, 0.4 * cm)]
story += [
    H2("Order lifecycle"),
    P("Server-validated transitions only:"),
    CODE(
        "pending    → paid | cancelled | failed\n"
        "paid       → processing | cancelled | refunded\n"
        "processing → shipped | cancelled\n"
        "shipped    → delivered | refunded\n"
        "delivered  → refunded\n"
    ),
    P("Every transition writes an OrderStatusEvent row, so you have a full audit trail "
      "per order. Invalid transitions return HTTP 409 with the list of allowed targets."),
    PageBreak(),
]

# 12. curl walkthrough
story += [
    H1("12. End-to-end walkthrough with curl"),
    P("Steps below assume the server is up and seeded."),
    H3("Login as a customer"),
    CODE("curl -X POST http://localhost:8000/auth/login \\\n"
         "  -d 'username=alice@example.com&password=password'\n"
         "# -> { \"access_token\": \"eyJ...\", \"refresh_token\": \"eyJ...\" }\n"
         "TOKEN=\"paste-access-token-here\""),
    H3("Browse the catalog"),
    CODE("curl http://localhost:8000/categories\n"
         "curl 'http://localhost:8000/products?category_id=1&sort=price_asc'\n"
         "curl http://localhost:8000/products/aurora-phone-x"),
    H3("Build a cart"),
    CODE("curl -X POST http://localhost:8000/cart/items \\\n"
         "  -H \"Authorization: Bearer $TOKEN\" -H \"Content-Type: application/json\" \\\n"
         "  -d '{\"variant_id\":1,\"quantity\":2}'\n\n"
         "curl -X POST http://localhost:8000/cart/apply-coupon \\\n"
         "  -H \"Authorization: Bearer $TOKEN\" -H \"Content-Type: application/json\" \\\n"
         "  -d '{\"code\":\"WELCOME10\"}'"),
    H3("Quote totals and check out"),
    CODE("curl -X POST http://localhost:8000/shipping/quote \\\n"
         "  -H \"Authorization: Bearer $TOKEN\" -H \"Content-Type: application/json\" \\\n"
         "  -d '{\"shipping_method_id\":1,\"address\":{\"line1\":\"123 Main St\",\"city\":\"Berlin\",\"state\":\"BE\",\"postal_code\":\"10115\",\"country\":\"DE\"}}'\n\n"
         "curl -X POST http://localhost:8000/checkout \\\n"
         "  -H \"Authorization: Bearer $TOKEN\" -H \"Content-Type: application/json\" \\\n"
         "  -d '{\"shipping_method_id\":1,\"shipping_address\":{\"line1\":\"123 Main St\",\"city\":\"Berlin\",\"state\":\"BE\",\"postal_code\":\"10115\",\"country\":\"DE\"}}'"),
    H3("Admin actions"),
    CODE("ADMIN=$(curl -s -X POST http://localhost:8000/auth/login \\\n"
         "  -d 'username=admin@shop.local&password=admin123' | jq -r '.access_token')\n\n"
         "curl http://localhost:8000/admin/dashboard -H \"Authorization: Bearer $ADMIN\"\n\n"
         "curl -X PATCH http://localhost:8000/admin/orders/1/status \\\n"
         "  -H \"Authorization: Bearer $ADMIN\" -H \"Content-Type: application/json\" \\\n"
         "  -d '{\"status\":\"processing\",\"note\":\"Picked from warehouse\"}'"),
    PageBreak(),
]

# 13. Postman
story += [
    H1("13. Using the Postman collection"),
    P("A complete Postman collection lives in the <font face='Courier'>postman/</font> "
      "folder. It contains 64 requests across 19 folders, one per module."),
    H2("Importing"),
    *bullets([
        "Open Postman and click Import.",
        "Drop in <font face='Courier'>FastAPI-Ecommerce.postman_collection.json</font> "
        "and <font face='Courier'>FastAPI-Ecommerce.postman_environment.json</font>.",
        "Select the <i>FastAPI Ecommerce - Local</i> environment in the top right.",
        "The <font face='Courier'>{{API}}</font> variable defaults to "
        "<font face='Courier'>http://localhost:8000</font>.",
    ]),
    H2("Automatic token handling"),
    P("The Login requests run a test script that writes <font face='Courier'>access_token</font> "
      "and <font face='Courier'>refresh_token</font> into the environment. The collection-level "
      "Bearer auth then injects them automatically into every customer request. Admin folders "
      "override that to use <font face='Courier'>admin_access_token</font>."),
    H2("Folder map"),
    P("Health, Auth, Users, Categories, Products, Cart, Wishlist, Shipping, "
      "Orders & Checkout, Payments, Reviews, Admin — Categories, Admin — Products, "
      "Admin — Inventory, Admin — Uploads, Admin — Coupons, Admin — Orders, "
      "Admin — Reviews, Admin — Dashboard."),
    P("Every request in the collection has a written description: what it does, "
      "what fields are required, and what the common error responses look like."),
    PageBreak(),
]

# 14. Tests
story += [
    H1("14. Running tests"),
    P("Create the test database once:"),
    CODE("mysql -uroot -prootpass -e \"CREATE DATABASE IF NOT EXISTS ecommerce_test;\""),
    P("Then run pytest from the project root:"),
    CODE("pytest"),
    P("The conftest.py drops and recreates tables in the test database at session start "
      "and overrides the FastAPI <font face='Courier'>get_db</font> dependency. Included "
      "tests cover:"),
    *bullets([
        "<b>test_health.py</b> — health endpoint",
        "<b>test_auth.py</b> — register, duplicate-email conflict, login, unauthenticated profile",
        "<b>test_cart_checkout.py</b> — catalog setup followed by adding to cart",
        "<b>test_inventory.py</b> — reserve / over-reserve / commit / on_hand math",
    ]),
    Spacer(1, 0.4 * cm),
    H1("15. Background workers (Celery)"),
    P("Celery is wired up with two responsibilities:"),
    kv_table([
        ["Task", "When"],
        ["send_order_confirmation(order_id)",
         "Enqueued on successful checkout. Logs a structured line in this demo."],
        ["sweep_expired_reservations()",
         "Beat schedule, every minute. Releases held reservations whose TTL has passed."],
    ]),
    P("Worker + beat are started together inside the worker container "
      "(docker-compose.yml). Locally:"),
    CODE("celery -A app.workers.celery_app worker --beat -l info"),
    PageBreak(),
]

# 16. Migrations
story += [
    H1("16. Database migrations"),
    P("Alembic is configured with a sync URL "
      "(<font face='Courier'>mysql+pymysql://…</font>) for migrations, while the app uses "
      "the async URL (<font face='Courier'>mysql+aiomysql://…</font>). Both point at the "
      "same database."),
    CODE("alembic upgrade head                                    # apply\n"
         "alembic revision --autogenerate -m \"add ...\"            # new revision\n"
         "alembic downgrade -1                                    # roll back one step"),
    P("The baseline migration (0001_baseline.py) imports every module's models and runs "
      "<font face='Courier'>Base.metadata.create_all</font>. Subsequent schema changes get "
      "their own autogenerated revisions."),
    Spacer(1, 0.4 * cm),
    H1("17. Error model"),
    P("Every error response uses the same shape:"),
    CODE('{\n  "error": "not_found",\n  "message": "Product not found: 99",\n  "details": {}\n}'),
    kv_table([
        ["HTTP", "error / when"],
        ["400", "validation_error — domain validation (e.g. wrong password)"],
        ["401", "unauthorized — missing or invalid token"],
        ["402", "payment_failed — mock gateway declined the charge"],
        ["403", "forbidden — authenticated but lacking the required role"],
        ["404", "not_found — resource missing or not accessible"],
        ["409", "conflict — duplicate or business-rule conflict"],
        ["422", "validation_error — Pydantic schema validation failed"],
    ]),
    PageBreak(),
]

# 18. Troubleshooting
story += [
    H1("18. Troubleshooting"),
    H3("alembic upgrade head fails with 'Can't connect to MySQL'"),
    P("The MySQL container takes about ten seconds to be ready on first boot. "
      "Wait a bit, then retry. Check <font face='Courier'>docker compose logs mysql</font>."),
    H3("Login returns 422 instead of a token"),
    P("/auth/login expects form-urlencoded (OAuth2 password flow), not JSON. Use "
      "<font face='Courier'>-d 'username=...&amp;password=...'</font> with curl, or the "
      "<i>x-www-form-urlencoded</i> body type in Postman."),
    H3("Checkout returns 409 'Insufficient stock'"),
    P("The variant does not have enough <font face='Courier'>on_hand - reserved</font> stock. "
      "Run <font face='Courier'>GET /admin/inventory</font> to inspect — and remember that "
      "other in-flight checkouts may be holding reservations."),
    H3("Reviews always return 400 'You can only review products you have purchased'"),
    P("Reviews are purchase-verified. You need an order in the <font face='Courier'>delivered</font> "
      "state containing that product. Move it through "
      "<font face='Courier'>paid → processing → shipped → delivered</font> via "
      "<font face='Courier'>PATCH /admin/orders/{id}/status</font>."),
    H3("Refresh token rejected after working once"),
    P("Refresh tokens are rotated — each successful "
      "<font face='Courier'>/auth/refresh</font> revokes the previous one. Always use the "
      "newest refresh token, not an old copy."),
    H3("Celery worker logs OperationalError"),
    P("Redis is not reachable. With Docker, check "
      "<font face='Courier'>docker compose ps</font>. Locally, make sure Redis is running "
      "and <font face='Courier'>CELERY_BROKER_URL</font> points at the right port."),
    PageBreak(),
]

# 19. Not included
story += [
    H1("19. What is intentionally not included"),
    P("The following are deferred so the first cut stays shippable. The architecture is "
      "ready to take them on without restructuring:"),
    *bullets([
        "Real payment gateway integration (Stripe, Razorpay, etc.)",
        "Real email or SMS provider (the Celery task logs to stdout)",
        "Elasticsearch or full-text search (MySQL LIKE is used)",
        "Recommendations or personalisation",
        "Multi-vendor / marketplace features",
        "Internationalisation, multi-currency",
        "WebSocket / SSE notifications",
        "Rate limiting, WAF, CDN",
        "Kubernetes manifests, production hardening",
    ]),
    Spacer(1, 0.5 * cm),
    P("To swap in real providers, replace the relevant service implementation while "
      "keeping its public interface. For payments, that means a new "
      "<font face='Courier'>PaymentService</font> class that calls Stripe / Razorpay; "
      "the OrderService continues to call <font face='Courier'>payment.charge_order(...)</font> "
      "as before."),
    Spacer(1, 1 * cm),
    P("<i>End of guide.</i> Open the README.md for the same content with hyperlinks, "
      "and the Postman collection in <font face='Courier'>postman/</font> for hands-on "
      "exploration of every endpoint.", "body"),
]


doc = SimpleDocTemplate(
    str(OUT),
    pagesize=A4,
    leftMargin=2 * cm,
    rightMargin=2 * cm,
    topMargin=2 * cm,
    bottomMargin=2 * cm,
    title="FastAPI Ecommerce Backend — Project Guide",
    author="FastAPI Ecommerce Project",
)

doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"PDF written to {OUT}")
