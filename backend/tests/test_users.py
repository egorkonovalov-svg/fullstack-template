import pytest


@pytest.mark.asyncio
async def test_get_me(client):
    reg = await client.post("/auth/register", json={"email": "me@example.com", "password": "secret123", "name": "Alice"})
    token = reg.json()["access_token"]

    resp = await client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"
    assert resp.json()["name"] == "Alice"


@pytest.mark.asyncio
async def test_update_me(client):
    reg = await client.post("/auth/register", json={"email": "upd@example.com", "password": "secret123"})
    token = reg.json()["access_token"]

    resp = await client.put("/users/me", json={"name": "Bob"}, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Bob"


@pytest.mark.asyncio
async def test_get_me_no_auth(client):
    resp = await client.get("/users/me")
    assert resp.status_code == 403  # HTTPBearer returns 403 for missing Authorization header
