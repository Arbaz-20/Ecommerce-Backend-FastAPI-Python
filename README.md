# FastAPI Ecommerce Backend

A complete, production-shaped ecommerce REST API built with **FastAPI**, **SQLAlchemy 2.0 (async)**, **MySQL 8**, **Celery + Redis**, and **Alembic**. The codebase follows a **Service-Oriented Architecture (SOA)** inside a single deployable app — every module has clear `router → service → repository → model` layers and talks to other modules only through service interfaces.

This README walks you from **zero → running app → calling every endpoint**. Read it top to bottom.

---

## Table of contents

1. [What you get](#1-what-you-get)
2. [Tech stack](#2-tech-stack)
3. [Project layout](#3-project-layout)
4. [Prerequisites](#4-prerequisites)
5. [Quick start — Docker (recommended)](#5-quick-start--docker-recommended)
6. [Local setup (no Docker)](#6-local-setup-no-docker)
7. [Configuration](#7-configuration)
8. [Seed data and accounts](#8-seed-data-and-accounts)
9. [Project tour — module by module](#9-project-tour--module-by-module)
10. [Architecture deep dive](#10-architecture-deep-dive)
11. [End-to-end walkthrough (curl)](#11-end-to-end-walkthrough-curl)
12. [Using the Postman collection](#12-using-the-postman-collection)
13. [Running tests](#13-running-tests)
14. [Background workers (Celery)](#14-background-workers-celery)
15. [Database migrations](#15-database-migrations)
16. [Error model](#16-error-model)
17. [Troubleshooting](#17-troubleshooting)
18. [What's intentionally not included](#18-whats-intentionally-not-included)
19. [Project layout reference](#19-project-layout-reference)

---

## 1. What you get

- **JWT auth** — access + refresh, hashed refresh tokens with rotation and revocation
- **Users** with multiple shipping addresses + default-address flag
- **Nested product categories**
- **Products** with multiple variants (SKU/size/color) and ordered images
- **Inventory** with reservation holds — prevents overselling during checkout (`SELECT ... FOR UPDATE`, TTL + automatic sweep)
- **Image upload** to local filesystem, served via `/static/*`, with magic-byte sniffing
- **Cart, wishlist, coupons** (percent / fixed)
- **Shipping** methods + tax calculation
- **Checkout** flow: reserve stock → quote → create order → charge mock payment → commit-or-release → enqueue confirmation email
- **Order lifecycle** with validated status transitions and a full event history
- **Mock payment gateway** with configurable success probability
- **Product reviews** with purchase verification, plus denormalized rating/count on the product row
- **Admin endpoints** — catalog management, order operations, coupon management, review moderation, dashboards & reports
- **Background tasks** — Celery worker for confirmation emails + Celery beat for the reservation sweep
- **Structured JSON logging** with request IDs end-to-end
- **Alembic migrations** + an idempotent **seed script**
- **Docker Compose** for one-command local dev (MySQL, Redis, API, worker)
- **Postman collection** with 64 requests in 19 folders, environment file, and auto-populated tokens
- **Pytest suite** covering health, auth, inventory reservations, and cart flow

---

## 2. Tech stack

| Concern | Choice |
| --- | --- |
| Language | Python 3.11+ |
| Web framework | FastAPI |
| ASGI server | Uvicorn |
| ORM | SQLAlchemy 2.0 (async) + aiomysql |
| Database | MySQL 8 |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| Auth | python-jose (JWT) + passlib[bcrypt] |
| Async tasks | Celery 5 + Redis 7 |
| File storage | Local filesystem under `uploads/`, served via `StaticFiles` |
| Tests | pytest + httpx + pytest-asyncio |
| Local dev | Docker Compose |

---

## 3. Project layout

```
FastAPI Ecommerce Backend/
├── app/
│   ├── core/                 # config, db, security, deps, exceptions, logging, pagination
│   ├── modules/
│   │   ├── auth/             # register/login/refresh/logout
│   │   ├── users/            # profile, addresses, refresh_tokens table
│   │   ├── categories/       # nested category tree + admin CRUD
│   │   ├── products/         # products, variants, images + admin CRUD
│   │   ├── inventory/        # stock items, reservations, admin adjust
│   │   ├── uploads/          # admin image upload
│   │   ├── cart/             # cart, items, coupon attach
│   │   ├── coupons/          # coupon admin CRUD + validate/discount calc
│   │   ├── wishlist/
│   │   ├── orders/           # checkout + lifecycle
│   │   ├── payments/         # mock gateway
│   │   ├── shipping/         # methods + shipping/tax calc
│   │   ├── reviews/          # purchase-verified, auto rating recompute
│   │   └── admin/            # dashboard + reports
│   ├── workers/              # Celery app + tasks
│   └── main.py               # FastAPI app, routers, middleware
├── migrations/               # Alembic
├── scripts/seed.py           # sample data
├── postman/                  # Postman collection + environment
├── tests/                    # pytest suite
├── docs/superpowers/specs/   # design spec
├── docs/guide/               # generated PDF guide
├── uploads/                  # served via /static/
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── pytest.ini
├── requirements.txt
├── .env.example
└── README.md                 # this file
```

Every `app/modules/<x>/` follows the same shape:

```
__init__.py
router.py        # APIRouter — HTTP, Pydantic in/out
service.py       # business logic + cross-module orchestration
repository.py    # SQLAlchemy queries
models.py        # ORM tables
schemas.py       # Pydantic in/out
exceptions.py    # module-specific exceptions (optional)
```

---

## 4. Prerequisites

| Path | Need |
| --- | --- |
| **Docker** (recommended) | Docker Desktop or Docker Engine + `docker compose` |
| **Without Docker** | Python 3.11+, MySQL 8 running locally, Redis 7 running locally |

You don't need to install MySQL or Redis if you go the Docker route — Compose brings them up for you.

---

## 5. Quick start — Docker (recommended)

```bash
# 1. Copy env file
cp .env.example .env

# 2. Bring up MySQL, Redis, API, Celery worker
docker compose up -d

# 3. Wait a few seconds, then create the schema
docker compose exec api alembic upgrade head

# 4. Seed sample data (admin, customers, categories, products, shipping, coupon)
docker compose exec api python scripts/seed.py

# 5. Open Swagger UI
# http://localhost:8000/docs
```

Inspect logs at any time:
```bash
docker compose logs -f api
docker compose logs -f worker
```

Tear down (preserves volumes):
```bash
docker compose down
```

Tear down and wipe data:
```bash
docker compose down -v
```

---

## 6. Local setup (no Docker)

```bash
# 1. Create virtualenv
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install deps
pip install -r requirements.txt

# 3. Have MySQL 8 and Redis running locally.
#    Adjust .env so DB_HOST=127.0.0.1 (instead of "mysql") and REDIS_URL points to localhost.

# 4. Create the database
mysql -uroot -prootpass -e "CREATE DATABASE IF NOT EXISTS ecommerce;"

# 5. Run migrations + seed
export PYTHONPATH=.                 # Windows PowerShell: $env:PYTHONPATH="."
alembic upgrade head
python scripts/seed.py

# 6. Run the API
uvicorn app.main:app --reload

# 7. In another shell — Celery worker + beat
celery -A app.workers.celery_app worker --beat -l info
```

---

## 7. Configuration

All settings come from environment variables (loaded from `.env`). See `.env.example` for the canonical list.

| Key | Default | Meaning |
| --- | --- | --- |
| `APP_ENV` | `development` | Free-form environment label |
| `DEBUG` | `true` | Enables SQLAlchemy echo + FastAPI debug |
| `SECRET_KEY` | `change-me` | **JWT signing secret — set this to a long random string in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `DB_HOST` | `mysql` | Database host (`mysql` for Docker, `127.0.0.1` for local) |
| `DB_PORT` | `3306` | |
| `DB_USER` | `root` | |
| `DB_PASSWORD` | `rootpass` | |
| `DB_NAME` | `ecommerce` | Primary database |
| `DB_NAME_TEST` | `ecommerce_test` | Test database |
| `REDIS_URL` | `redis://redis:6379/0` | Reserved for app cache |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Celery broker (Redis) |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/2` | Celery results |
| `UPLOAD_DIR` | `uploads` | Filesystem path for uploads |
| `MAX_UPLOAD_SIZE_MB` | `5` | Single-file upload limit |
| `SHIPPING_TAX_RATE` | `0.08` | Flat tax rate applied at checkout |
| `PAYMENT_SUCCESS_RATE` | `0.9` | Mock gateway success probability (0.0–1.0) |

---

## 8. Seed data and accounts

`scripts/seed.py` is idempotent — safe to re-run. It populates:

- **Users**
  - Admin: `admin@shop.local` / `admin123`
  - Customers: `alice@example.com` / `password`, `bob@example.com` / `password`
- **Categories** — 5 top-level (Electronics, Clothing, Home, Books, Sports) and 2 nested (Phones, Laptops under Electronics)
- **Products** — ~10 products across categories, with 1–3 variants each and stock seeded
- **Shipping methods** — `standard` and `express`
- **Coupon** — `WELCOME10` (10% off, min subtotal 50)

---

## 9. Project tour — module by module

Each module owns its own URL prefix, models, and business logic. Customer-facing routes are at the root; admin routes are under `/admin/*`.

| Module | Public routes | Admin routes | Notes |
| --- | --- | --- | --- |
| **auth** | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` | — | OAuth2 password flow for login (form-urlencoded). Refresh tokens are hashed (SHA-256) before storage and rotated on use. |
| **users** | `/users/me`, `/users/me/addresses/*` | — | Profile, change-password, full address-book CRUD with default-address flag. |
| **categories** | `/categories`, `/categories/{slug}` | `/admin/categories/*` | Self-referencing tree. Slugs are unique and URL-friendly. |
| **products** | `/products`, `/products/{slug}` | `/admin/products/*` (incl. variants & images) | List supports filters: `category_id`, `q`, `min_price`, `max_price`, `sort`. |
| **inventory** | — (used internally) | `/admin/inventory/*` | Two tables: `stock_items` (on_hand/reserved per variant) and `stock_reservations` (TTL holds). |
| **uploads** | — | `/uploads/images` | JPG/PNG/WEBP only, magic-byte verified, max 5MB. Returns `/static/products/…` URL. |
| **cart** | `/cart`, `/cart/items/*`, `/cart/apply-coupon`, `/cart/coupon` | — | One cart per user. Coupon is held on the cart and applied at checkout. |
| **coupons** | — (used by `cart`) | `/admin/coupons/*` | `percent` (≤100%) or `fixed`. Optional date window, max-uses, min-subtotal. |
| **wishlist** | `/wishlist`, `/wishlist/{product_id}` | — | One row per (user, product). |
| **orders** | `/checkout`, `/orders`, `/orders/{id}`, `/orders/{id}/cancel` | `/admin/orders/*` | See checkout flow below. Status transitions are validated server-side. |
| **payments** | `/payments/webhook` (stub) | — | Mock gateway charges with configurable success probability. |
| **shipping** | `/shipping/methods`, `/shipping/quote` | — | Quote depends on the current cart and chosen method. Tax = `SHIPPING_TAX_RATE * subtotal`. |
| **reviews** | `/products/{id}/reviews`, `/reviews/{id}` | `/admin/reviews/{id}/approve`, `/admin/reviews/{id}/reject` | Only users with a `delivered` order containing the product may review. |
| **admin** | — | `/admin/dashboard`, `/admin/reports/sales`, `/admin/reports/low-stock` | Aggregations only — actual CRUD lives in the relevant modules under `/admin/*`. |

---

## 10. Architecture deep dive

### 10.1 Layering

```
┌─────────────────────────────────────────────────────────┐
│ Router (HTTP)        Pydantic schemas, FastAPI deps      │
├─────────────────────────────────────────────────────────┤
│ Service              Use cases + cross-module calls      │
├─────────────────────────────────────────────────────────┤
│ Repository           SQLAlchemy queries (DB only)        │
├─────────────────────────────────────────────────────────┤
│ Model                ORM tables                          │
└─────────────────────────────────────────────────────────┘
```

**Rules** the code follows consistently:
- Routers never touch the DB directly. They shape requests/responses and call a service.
- Cross-module reads/writes go through *another module's service*, never another module's repository or model.
- Repositories know nothing about other modules. They take primitives or ORM objects and return ORM objects.
- Pydantic schemas live at the router boundary. Services pass ORM models internally.

This keeps the boundaries explicit. Want to split a module into its own service later? You only need to give the service a network transport — domain logic doesn't move.

### 10.2 Transactions

A typical router pattern:

```python
@router.post("/cart/items", response_model=CartOut)
async def add_item(data: CartItemIn, user=Depends(get_current_user), db=Depends(get_db)):
    result = await CartService(db).add_item(user.id, data)
    await db.commit()
    return result
```

- Routers commit once on the way out.
- Services use `await db.flush()` mid-transaction to get generated IDs / load relationships.
- Multi-step flows like checkout span one large transaction up to (but not including) the payment call.

### 10.3 Checkout flow (the interesting one)

```
POST /checkout
 │
 ├─► CartService.get → items
 ├─► For each item: InventoryService.reserve(variant_id, qty, ttl=10min)
 │       on any failure: release prior reservations, return 409
 ├─► CouponService.validate(cart.coupon, subtotal)  [if any]
 ├─► ShippingService.calculate(subtotal, item_count, method) → totals
 ├─► OrderService.create(cart, totals)  [status=pending]
 ├─► PaymentService.charge(order)        ◄─── mock gateway
 │     ┌────────────────┐         ┌────────────────┐
 │     │  SUCCEEDED     │         │   FAILED        │
 │     │                │         │                 │
 │     ├─ InventoryService.commit_all
 │     ├─ CouponService.increment_use
 │     ├─ OrderService.mark_paid (status=paid)
 │     ├─ CartService.clear
 │     └─ enqueue: send_order_confirmation
 │                              ├─ InventoryService.release_all
 │                              ├─ OrderService.mark_failed (status=failed)
 │                              └─ return 402 PaymentRequiredError
```

### 10.4 Inventory safety

`StockItem(variant_id, on_hand, reserved)` is the single source of truth.
A reservation atomically increments `reserved`; commit decrements both `on_hand` and `reserved`; release decrements only `reserved`. All inventory mutations use `SELECT ... FOR UPDATE` to serialize concurrent checkouts of the same variant.

Reservations have a 10-minute TTL by default. A Celery beat task (`sweep_expired_reservations`) runs every minute and releases stuck holds.

### 10.5 Money

All money columns are `DECIMAL(10,2)`. All money in Python is `Decimal`. No floats anywhere in pricing.

### 10.6 Auth flow

1. `POST /auth/register` creates a user.
2. `POST /auth/login` issues `{access_token, refresh_token}`. Refresh token is hashed (SHA-256) and stored in `refresh_tokens` with `expires_at`.
3. `POST /auth/refresh` decodes the refresh token, verifies it's not revoked or expired, revokes it (rotation), and issues a fresh pair.
4. `POST /auth/logout` marks the refresh token as revoked.

Access tokens carry `sub` (user id) and `role`. Two roles: `customer`, `admin`. Use `Depends(get_current_user)` for any authenticated route, `Depends(require_admin)` for admin-only.

---

## 11. End-to-end walkthrough (curl)

```bash
# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"shopper@example.com","password":"hunter22","full_name":"Sam Shopper"}'

# Login (note: form-urlencoded, OAuth2 password flow)
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -d 'username=shopper@example.com&password=hunter22' | jq -r '.access_token')

# Browse
curl http://localhost:8000/categories
curl 'http://localhost:8000/products?category_id=1&sort=price_asc'
curl http://localhost:8000/products/aurora-phone-x

# Add address
curl -X POST http://localhost:8000/users/me/addresses \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"label":"Home","line1":"123 Main St","city":"Berlin","state":"BE","postal_code":"10115","country":"DE","is_default":true}'

# Add item to cart, apply coupon
curl -X POST http://localhost:8000/cart/items \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"variant_id":1,"quantity":2}'
curl -X POST http://localhost:8000/cart/apply-coupon \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"code":"WELCOME10"}'

# Quote totals
curl -X POST http://localhost:8000/shipping/quote \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"shipping_method_id":1,"address":{"line1":"123 Main St","city":"Berlin","state":"BE","postal_code":"10115","country":"DE"}}'

# Checkout (mock payment — 90% success by default)
curl -X POST http://localhost:8000/checkout \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"shipping_method_id":1,"shipping_address":{"line1":"123 Main St","city":"Berlin","state":"BE","postal_code":"10115","country":"DE"}}'

# Orders
curl http://localhost:8000/orders -H "Authorization: Bearer $TOKEN"

# Admin
ADMIN=$(curl -s -X POST http://localhost:8000/auth/login \
  -d 'username=admin@shop.local&password=admin123' | jq -r '.access_token')
curl http://localhost:8000/admin/dashboard -H "Authorization: Bearer $ADMIN"

curl -X PATCH http://localhost:8000/admin/orders/1/status \
  -H "Authorization: Bearer $ADMIN" -H "Content-Type: application/json" \
  -d '{"status":"processing","note":"Picked from warehouse"}'
```

---

## 12. Using the Postman collection

A complete Postman collection lives at [postman/](postman/) — 64 requests across 19 folders mirroring the modules. Tokens are populated automatically by the login requests' test scripts.

See [postman/README.md](postman/README.md) for import and usage instructions.

---

## 13. Running tests

```bash
# Create the test DB once
mysql -uroot -prootpass -e "CREATE DATABASE IF NOT EXISTS ecommerce_test;"

# Run
pytest
```

`tests/conftest.py` drops and recreates tables in the test DB at session start. Test layout mirrors `app/modules/`.

Included tests cover:
- `tests/test_health.py` — liveness
- `tests/test_auth.py` — register, duplicate-email conflict, login, unauthenticated profile fetch
- `tests/test_cart_checkout.py` — catalog setup + cart add
- `tests/test_inventory.py` — reserve / over-reserve / commit / on_hand math

---

## 14. Background workers (Celery)

Celery is wired up with two responsibilities:

| Task | When |
| --- | --- |
| `send_order_confirmation(order_id)` | Enqueued on successful checkout. Logs a structured line in this demo — swap in a real email backend in `app/workers/tasks.py`. |
| `sweep_expired_reservations()` | Beat schedule: every minute. Releases stock holds whose `expires_at` is past. |

Worker + beat together:

```bash
docker compose logs -f worker
# or locally:
celery -A app.workers.celery_app worker --beat -l info
```

---

## 15. Database migrations

Alembic is configured with a sync URL (`mysql+pymysql://…`) under the hood, while the app uses async (`mysql+aiomysql://…`). Both point to the same database.

```bash
# Apply migrations
alembic upgrade head

# Create a new revision (autogenerate after changing models)
alembic revision --autogenerate -m "add coupons.is_one_time flag"

# Roll back one step
alembic downgrade -1
```

The baseline migration (`0001_baseline.py`) imports every module's models and runs `Base.metadata.create_all` — a clean starting point. Further changes get their own autogenerated revisions.

---

## 16. Error model

Every error response follows this shape:

```json
{
  "error": "not_found",
  "message": "Product not found: 99",
  "details": {}
}
```

Common error codes:

| HTTP | `error` | When |
| --- | --- | --- |
| 400 | `validation_error` | Domain validation (e.g. wrong password, invalid coupon) |
| 401 | `unauthorized` | Missing or invalid token |
| 402 | `payment_failed` | Mock gateway declined the charge |
| 403 | `forbidden` | Authenticated but lacking the required role |
| 404 | `not_found` | Resource doesn't exist or isn't accessible |
| 409 | `conflict` | Duplicate (email, SKU) or business-rule conflict (insufficient stock, invalid transition) |
| 422 | `validation_error` | Pydantic schema validation failed |

---

## 17. Troubleshooting

**`docker compose exec api alembic upgrade head` fails with "Can't connect to MySQL"**
The `mysql` container takes ~10 seconds to be ready on first boot. Wait and retry, or check `docker compose logs mysql`.

**Login returns 422 instead of a token**
The `/auth/login` endpoint expects form-urlencoded (OAuth2 password flow), not JSON. Use `-d 'username=...&password=...'` with curl, or the `x-www-form-urlencoded` body type in Postman.

**Checkout returns 409 "Insufficient stock"**
The variant you're trying to buy doesn't have enough `on_hand - reserved` stock. Run `GET /admin/inventory` to inspect — and remember other in-flight checkouts may be holding reservations.

**Reviews always return 400 "You can only review products you have purchased and received"**
Reviews are purchase-verified — you need an order in the `delivered` state containing that product. Walk it through `paid → processing → shipped → delivered` via `PATCH /admin/orders/{id}/status`.

**Refresh token rejected after working once**
Refresh tokens are rotated — each successful `/auth/refresh` revokes the prior one. Use the most recent refresh token, not an old copy.

**Celery worker logs `kombu.exceptions.OperationalError`**
Redis isn't reachable. With Docker, check `docker compose ps`. Locally, make sure Redis is running and `CELERY_BROKER_URL` points at the right port.

---

## 18. What's intentionally not included

Deferred to keep the first cut shippable:

- Real payment gateway (Stripe, Razorpay, etc.)
- Real email/SMS provider (Celery task logs to stdout)
- Elasticsearch / full-text search (uses MySQL `LIKE`)
- Recommendations / personalization
- Multi-vendor / marketplace features
- Internationalization, multi-currency
- WebSocket / SSE notifications
- Rate limiting, WAF, CDN
- Kubernetes manifests, production hardening

The architecture is intentionally ready to take any of these on without restructuring — they would slot in as new modules or replacements for existing ones (e.g., swap `PaymentService` for a Stripe-backed implementation behind the same interface).

---

## 19. Project layout reference

Full file tree (excluding `__pycache__`, `uploads/products/*`):

```
app/
├── core/
│   ├── config.py        Pydantic Settings
│   ├── db.py            async engine, session factory, get_db dep, Base
│   ├── deps.py          get_current_user, require_admin, CurrentUser
│   ├── exceptions.py    AppException tree + global handlers
│   ├── logging.py       JSON logging + request middleware
│   ├── pagination.py    PageParams, Page[T] envelope
│   └── security.py      JWT encode/decode, bcrypt password ops
├── main.py              FastAPI app, CORS, static, all routers
├── modules/<x>/
│   ├── router.py
│   ├── service.py
│   ├── repository.py
│   ├── models.py
│   ├── schemas.py
│   └── exceptions.py
└── workers/
    ├── celery_app.py    Celery instance + beat schedule
    └── tasks.py         send_order_confirmation, sweep_expired_reservations
migrations/
├── env.py
├── script.py.mako
└── versions/0001_baseline.py
postman/
├── FastAPI-Ecommerce.postman_collection.json
├── FastAPI-Ecommerce.postman_environment.json
└── README.md
scripts/
└── seed.py
tests/
├── conftest.py
├── test_auth.py
├── test_cart_checkout.py
├── test_health.py
└── test_inventory.py
docs/
├── superpowers/specs/2026-06-21-fastapi-ecommerce-backend-design.md
└── guide/FastAPI-Ecommerce-Guide.pdf
docker-compose.yml
Dockerfile
alembic.ini
.env.example
pytest.ini
requirements.txt
README.md
```

---

Open `http://localhost:8000/docs` for the auto-generated OpenAPI explorer once the server is running — every endpoint listed in [section 9](#9-project-tour--module-by-module) is documented there as well.
