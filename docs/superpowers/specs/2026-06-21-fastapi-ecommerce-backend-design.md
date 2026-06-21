# FastAPI Ecommerce Backend — Design Spec

**Date:** 2026-06-21
**Status:** Approved (design phase)
**Target dir:** `D:\Python Backend Projects\FastAPI Ecommerce Backend`

## 1. Goals

Build a full-featured ecommerce backend that exposes a REST API for a customer-facing storefront and an admin console. The system must be:

- **Modular** — clean SOA boundaries inside a single deployable app
- **Realistic** — covers the flows a real shop needs (catalog, cart, checkout, orders, reviews, coupons, inventory holds)
- **Operable** — runs locally with `docker compose up`; production-shaped without production-grade fluff
- **Extensible** — modules can be split into separate services later without rewriting domain logic

Out of scope: real payment gateway, real email provider, full-text search, recommendations, multi-vendor, i18n, websocket notifications, rate limiting.

## 2. Tech Stack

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
| Local dev | Docker Compose (mysql, redis, api, worker) |

## 3. Architecture

### 3.1 Pattern

Service-Oriented Architecture inside a single FastAPI app (modular monolith). Each domain module is a self-contained Python package with four explicit layers:

```
router  (HTTP, Pydantic in/out)
  └── service  (use cases, transactions, cross-module orchestration)
        └── repository  (DB queries, SQLAlchemy)
              └── model  (ORM table)
```

Rules:
- **Routers** only do request/response shaping and call services. No DB access.
- **Services** are the only place that knows about other modules. Cross-module calls go through *another service*, never another repository or model.
- **Repositories** know nothing about other modules. They take primitives or domain models and return ORM objects.
- **Schemas** (Pydantic) live at the router boundary. Internally, services pass ORM models or simple dataclasses.

### 3.2 Directory layout

```
FastAPI Ecommerce Backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── config.py             # Pydantic Settings
│   │   ├── db.py                 # async engine, session factory, get_db dep
│   │   ├── security.py           # JWT encode/decode, password hashing
│   │   ├── deps.py               # get_current_user, require_admin
│   │   ├── exceptions.py         # AppException base + handlers
│   │   ├── logging.py            # structured JSON logging
│   │   └── pagination.py         # shared page/limit + Page[T] response
│   ├── modules/
│   │   ├── auth/
│   │   ├── users/
│   │   ├── categories/
│   │   ├── products/
│   │   ├── inventory/
│   │   ├── uploads/
│   │   ├── cart/
│   │   ├── coupons/
│   │   ├── wishlist/
│   │   ├── orders/
│   │   ├── payments/
│   │   ├── shipping/
│   │   ├── reviews/
│   │   └── admin/
│   └── workers/
│       ├── celery_app.py
│       └── tasks.py              # send_order_confirmation, etc.
├── migrations/                   # Alembic
│   ├── env.py
│   └── versions/
├── tests/
│   ├── conftest.py
│   └── modules/<mirrors app/modules>
├── uploads/                      # gitignored
├── scripts/
│   └── seed.py
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── alembic.ini
├── pyproject.toml
├── requirements.txt
└── README.md
```

Each `app/modules/<x>/` contains:

```
__init__.py
router.py        # APIRouter, endpoints
service.py       # business logic
repository.py    # SQLAlchemy queries
models.py        # ORM tables
schemas.py       # Pydantic in/out
exceptions.py    # module-specific exceptions
```

### 3.3 Cross-cutting concerns

- **Auth.** JWT access token (15 min) + refresh token (7 days). Tokens carry `sub` (user id) and `role`. Roles: `customer`, `admin`. Dependencies: `get_current_user`, `require_admin`.
- **DB sessions.** Async session per request via `Depends(get_db)`. Services own transactions: `async with session.begin():` for multi-write operations.
- **Errors.** All modules raise subclasses of `AppException(status_code, code, message)`. A single global handler renders `{ "error": code, "message": ..., "details": ... }`. Pydantic validation errors get the same shape.
- **Validation.** Pydantic v2 schemas at the router. Field-level + model-level validators. Phone, email, money (Decimal), and slug formats centralized in `core/types.py`.
- **Pagination.** Shared `PageParams(page, size)` dep + `Page[T]` envelope `{ items, total, page, size, pages }`.
- **Logging.** JSON logs with `request_id`, `user_id`, `path`, `status`, `duration_ms` via middleware.
- **Config.** `Settings` (Pydantic) loaded from `.env`. Required keys listed in `.env.example`.
- **Money.** All prices stored as `DECIMAL(10,2)` and modeled as `Decimal` in Python. No floats anywhere in pricing.

## 4. Modules

For each module: purpose, key entities, key endpoints, notable rules.

### 4.1 auth
- `POST /auth/register` → create customer, return tokens
- `POST /auth/login` → tokens
- `POST /auth/refresh` → rotate tokens
- `POST /auth/logout` → invalidate refresh (server-side `refresh_tokens` table with `revoked_at`)
- Password hashing: bcrypt, cost 12.

### 4.2 users
Entities: `User(id, email, password_hash, full_name, phone, role, is_active, created_at)`, `Address(id, user_id, label, line1, line2, city, state, postal_code, country, is_default)`.
- `GET /users/me`, `PATCH /users/me`, `POST /users/me/change-password`
- `GET /users/me/addresses`, `POST`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/default`

### 4.3 categories
Entity: `Category(id, parent_id, name, slug, description, image_url, sort_order, is_active)`. Self-referential. Materialized path optional; for MVP, recursive query via `parent_id`.
- Public: `GET /categories` (tree), `GET /categories/{slug}`
- Admin: full CRUD under `/admin/categories`

### 4.4 products
Entities:
- `Product(id, category_id, name, slug, description, base_price, is_active, created_at)`
- `ProductVariant(id, product_id, sku, name, price, attributes_json)` — attributes like `{"size": "M", "color": "red"}`
- `ProductImage(id, product_id, url, alt, sort_order)`

Public: `GET /products` (filter by category, price range, search q, sort, paginate), `GET /products/{slug}`.
Admin: CRUD under `/admin/products`, with sub-routes for variants and images.

Search/filter: MySQL `LIKE` on name/description + indexed filters on category and price. No Elasticsearch.

### 4.5 inventory
Entity: `StockItem(variant_id PK, on_hand, reserved, updated_at)`, `StockReservation(id, variant_id, order_id NULL, quantity, expires_at, status)`.
- Service API (not exposed as HTTP): `reserve(variant_id, qty, ttl_minutes) -> reservation_id`, `commit(reservation_id)`, `release(reservation_id)`.
- A Celery beat task sweeps expired reservations.
- Admin: `GET /admin/inventory`, `PATCH /admin/inventory/{variant_id}` (manual adjustment with audit row).

Concurrency: stock decrements use `SELECT ... FOR UPDATE` within the reservation transaction.

### 4.6 uploads
- `POST /uploads/images` (admin) → saves to `uploads/products/{uuid}.{ext}`, returns URL
- Files served via `StaticFiles` mounted at `/static/`
- Allowed: jpg, png, webp; max 5MB; basic magic-byte check.

### 4.7 cart
Entity: `Cart(id, user_id UNIQUE, updated_at)`, `CartItem(id, cart_id, variant_id, quantity, unit_price_snapshot)`.
- `GET /cart`, `POST /cart/items`, `PATCH /cart/items/{id}`, `DELETE /cart/items/{id}`, `DELETE /cart`
- Quantity validated against current stock; `unit_price_snapshot` set at add time.

### 4.8 coupons
Entity: `Coupon(id, code UNIQUE, type [percent|fixed], value, min_subtotal, starts_at, ends_at, max_uses, uses_count, is_active)`.
- `POST /cart/apply-coupon`, `DELETE /cart/coupon`
- Admin CRUD under `/admin/coupons`

### 4.9 wishlist
Entity: `WishlistItem(id, user_id, product_id, created_at)` with unique `(user_id, product_id)`.
- `GET /wishlist`, `POST /wishlist/{product_id}`, `DELETE /wishlist/{product_id}`

### 4.10 orders
Entities:
- `Order(id, user_id, status, subtotal, discount_total, shipping_total, tax_total, grand_total, shipping_address_json, coupon_id NULL, shipping_method_id, placed_at)`
- `OrderItem(id, order_id, variant_id, product_name_snapshot, quantity, unit_price, line_total)`
- `OrderStatusEvent(id, order_id, from_status, to_status, note, created_at)`

Statuses: `pending → paid → processing → shipped → delivered`, plus `cancelled`, `refunded`. Transitions are validated by service.

Customer:
- `POST /checkout` (atomic: reserve stock → calculate totals → create order → call payment.charge → on success commit reservation, set `paid`; on fail release and 402)
- `GET /orders`, `GET /orders/{id}`, `POST /orders/{id}/cancel` (only if `pending` or `paid` and not yet shipped)

Admin:
- `GET /admin/orders`, `PATCH /admin/orders/{id}/status` (with allowed transitions)

### 4.11 payments
Mock gateway service.
- Entity: `Payment(id, order_id, provider, provider_ref, status, amount, created_at, raw_response_json)`
- `PaymentService.charge(order) -> Payment` simulates: returns `succeeded` 90% of the time, `failed` otherwise (deterministic in tests via a seeded random).
- Webhook stub: `POST /payments/webhook` (no-op in mock, present for shape).

### 4.12 shipping
- `ShippingMethod(id, name, base_cost, per_item_cost, is_active)` seeded with `standard` and `express`.
- Tax: flat configurable rate (`SHIPPING_TAX_RATE` env, default 0.08) applied to subtotal.
- `GET /shipping/methods`, `POST /shipping/quote` (cart + address → totals).

### 4.13 reviews
Entity: `Review(id, product_id, user_id, rating 1-5, title, body, is_approved, created_at)`. Unique `(product_id, user_id)`.
- `GET /products/{id}/reviews`, `POST /products/{id}/reviews` (must have a `delivered` order containing that product), `PATCH /reviews/{id}`, `DELETE /reviews/{id}`
- Admin: `PATCH /admin/reviews/{id}/approve|reject`
- Product list/detail exposes `avg_rating` and `review_count` (denormalized, updated on review insert/update via service).

### 4.14 admin
Aggregations only; CRUD lives in the relevant module under `/admin/*`.
- `GET /admin/dashboard` (sales today/7d/30d, low-stock count, pending orders, new users 7d)
- `GET /admin/reports/sales?from=&to=`
- `GET /admin/reports/low-stock`

## 5. Cross-module flows

### 5.1 Checkout

```
POST /checkout { shipping_method_id, shipping_address, coupon_code? }
  → cart_service.get_active_cart(user)
  → for each item: inventory_service.reserve(variant_id, qty, ttl=10min)
      on any failure: release prior reservations, return 409
  → coupons_service.apply(cart, coupon_code) (if provided)
  → shipping_service.quote(cart, address, method) → totals
  → orders_service.create(cart, totals, reservations) [status=pending]
  → payments_service.charge(order)
      success → inventory_service.commit_all(reservations)
                → orders_service.mark_paid(order)
                → enqueue celery task: send_order_confirmation
                → return order
      failure → inventory_service.release_all(reservations)
                → orders_service.mark_failed(order)
                → return 402
```

Entire flow wrapped in a single DB transaction up to (but not including) the payment call; payment + post-payment actions are a second transaction.

### 5.2 Review eligibility
`reviews_service.can_review(user_id, product_id)` queries `orders` for any `delivered` order containing a variant of this product. Cached per request.

## 6. Database

- One Alembic baseline migration generated from models after the first scaffold pass. Subsequent changes get their own revision.
- Indexes:
  - `users.email` (unique)
  - `products(slug)` (unique), `products(category_id, is_active)`, `products(name)` fulltext (optional)
  - `categories(slug)` (unique), `categories(parent_id)`
  - `orders(user_id, placed_at)`, `orders(status)`
  - `order_items(order_id)`, `order_items(variant_id)`
  - `stock_items(variant_id)` (PK), `stock_reservations(expires_at, status)`
  - `reviews(product_id, is_approved)`, unique `(product_id, user_id)`
  - `coupons(code)` (unique)
- All money columns: `DECIMAL(10,2)`. All timestamps: `DATETIME` UTC, `server_default=CURRENT_TIMESTAMP` where applicable.

## 7. Seed data (`scripts/seed.py`)

- 1 admin (`admin@shop.local` / `admin123`)
- 2 customers
- 5 categories (Electronics, Clothing, Home, Books, Sports), nested (Electronics → Phones, Laptops)
- ~20 products spread across categories, with 1–3 variants each and stock
- 2 shipping methods (standard, express)
- 1 active coupon (`WELCOME10` — 10% off, min subtotal 50)

Seed is idempotent (checks existence before inserting).

## 8. Testing

- `tests/conftest.py`: spins up a test MySQL DB (`ecommerce_test`), runs migrations, provides `client` fixture (httpx AsyncClient) and `db` fixture.
- Per-module:
  - **Service tests** — mock repository, exercise business rules (e.g., reservation expiry, status transitions, coupon limits).
  - **Router tests** — happy path + key error paths through the real DB.
- Targeted integration tests for the checkout flow (success, payment failure, stock conflict).

CI not configured (out of scope), but tests must run with `pytest -q` against a local MySQL via env vars.

## 9. Local dev

`docker-compose.yml` services:
- `mysql` (8, named volume, `MYSQL_DATABASE=ecommerce`)
- `redis` (7-alpine)
- `api` (builds from `Dockerfile`, depends on mysql+redis, runs `uvicorn app.main:app --reload`)
- `worker` (same image, `celery -A app.workers.celery_app worker --beat -l info`)

`README.md` covers:
1. `cp .env.example .env`
2. `docker compose up -d`
3. `docker compose exec api alembic upgrade head`
4. `docker compose exec api python scripts/seed.py`
5. Open `http://localhost:8000/docs`
6. curl examples for: register → login → list products → add to cart → checkout → list orders

## 10. Deliverables checklist

- [ ] Full source under `app/`
- [ ] Alembic baseline + functioning `upgrade head`
- [ ] `scripts/seed.py`
- [ ] `docker-compose.yml`, `Dockerfile`, `.env.example`
- [ ] `pytest` suite passing for the included tests
- [ ] `README.md` with setup + curl examples
- [ ] OpenAPI docs auto-generated at `/docs`

## 11. Non-goals (explicit)

- Real payment provider integration
- Real email/SMS provider (Celery task logs to stdout)
- Elasticsearch / advanced search
- Recommendations / personalization
- Multi-vendor / marketplace features
- Internationalization, multi-currency
- Websocket / SSE notifications
- Rate limiting, WAF, CDN
- Kubernetes manifests, production hardening

These are deliberately deferred to keep the first cut shippable.
