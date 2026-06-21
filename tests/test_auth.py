import pytest


@pytest.mark.asyncio
async def test_register_and_login(client):
    payload = {"email": "newuser@example.com", "password": "secret123", "full_name": "New User"}
    r = await client.post("/auth/register", json=payload)
    assert r.status_code == 201
    assert r.json()["email"] == payload["email"]

    # duplicate
    r2 = await client.post("/auth/register", json=payload)
    assert r2.status_code == 409

    # login
    r3 = await client.post(
        "/auth/login",
        data={"username": payload["email"], "password": payload["password"]},
    )
    assert r3.status_code == 200
    tokens = r3.json()
    assert "access_token" in tokens and "refresh_token" in tokens


@pytest.mark.asyncio
async def test_me_requires_auth(client):
    r = await client.get("/users/me")
    assert r.status_code == 401
