# Postman Collection

Two files live in this folder:

| File | Purpose |
| --- | --- |
| `FastAPI-Ecommerce.postman_collection.json` | All API endpoints, organized into 17 folders that mirror the backend modules. |
| `FastAPI-Ecommerce.postman_environment.json` | Environment variables (`API`, tokens). |

## How to import

1. Open Postman.
2. Click **Import** (top-left).
3. Drop both JSON files in.
4. In the top-right environment selector, choose **FastAPI Ecommerce - Local**.

That's it. The `{{API}}` variable defaults to `http://localhost:8000` — change it in the environment if your API runs elsewhere.

## How to use it

The collection is wired so you don't have to copy tokens around by hand.

1. **Run `Auth > Login`** with the seeded customer credentials (`alice@example.com` / `password`). Its test script saves `access_token` and `refresh_token` into the environment.
2. **Run `Auth > Login (Admin)`** with the seeded admin credentials (`admin@shop.local` / `admin123`). Its test script saves `admin_access_token` and `admin_refresh_token`.
3. After that, every request uses the right token automatically:
   - Customer folders (Cart, Wishlist, Orders, etc.) inherit the collection-level Bearer auth → `{{access_token}}`.
   - Admin folders (`Admin — …`) override auth to use `{{admin_access_token}}`.

## Folder map

```
Health
Auth                 register · login · login (admin) · refresh · logout
Users                me · update · change-password · addresses CRUD
Categories           list tree · get by slug
Products             list (with filters) · get by slug
Cart                 view · add/update/remove items · clear · apply/remove coupon
Wishlist             list · add · remove
Shipping             methods · quote
Orders & Checkout    checkout · list mine · get · cancel
Payments             webhook stub
Reviews              list · create · update · delete
Admin — Categories   create · update · delete
Admin — Products     product/variant/image CRUD
Admin — Inventory    list stock · adjust
Admin — Uploads      upload image
Admin — Coupons      list · create · update · delete
Admin — Orders       list · update status
Admin — Reviews      approve · reject
Admin — Dashboard    summary · sales report · low-stock report
```

Every request has a description explaining what it does, which fields are expected, and what the common error responses look like.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `API` | Base URL. Default: `http://localhost:8000` |
| `access_token` | Customer access token (set by `Auth > Login`) |
| `refresh_token` | Customer refresh token (set by `Auth > Login`) |
| `admin_access_token` | Admin access token (set by `Auth > Login (Admin)`) |
| `admin_refresh_token` | Admin refresh token (set by `Auth > Login (Admin)`) |
