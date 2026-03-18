import pytest

STRONG_PASSWORD = "Secret123!"


@pytest.mark.asyncio
async def test_register_success(client):
    resp = await client.post("/auth/register", json={"email": "test@example.com", "password": STRONG_PASSWORD})
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post("/auth/register", json={"email": "dup@example.com", "password": STRONG_PASSWORD})
    resp = await client.post("/auth/register", json={"email": "dup@example.com", "password": STRONG_PASSWORD})
    assert resp.status_code == 400
    # Must not reveal that email already exists (user enumeration prevention)
    assert "already" not in resp.json()["detail"].lower()
    assert resp.json()["detail"] == "Unable to create account"


@pytest.mark.asyncio
async def test_register_weak_password_too_short(client):
    resp = await client.post("/auth/register", json={"email": "weak@example.com", "password": "abc"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_weak_password_no_uppercase(client):
    resp = await client.post("/auth/register", json={"email": "weak2@example.com", "password": "secret123!"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_weak_password_no_digit(client):
    resp = await client.post("/auth/register", json={"email": "weak3@example.com", "password": "Secretpass!"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post("/auth/register", json={"email": "login@example.com", "password": STRONG_PASSWORD})
    resp = await client.post("/auth/login", json={"email": "login@example.com", "password": STRONG_PASSWORD})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post("/auth/register", json={"email": "wp@example.com", "password": STRONG_PASSWORD})
    resp = await client.post("/auth/login", json={"email": "wp@example.com", "password": "wrongpassword"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client):
    reg = await client.post("/auth/register", json={"email": "ref@example.com", "password": STRONG_PASSWORD})
    refresh_token = reg.json()["refresh_token"]

    resp = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_refresh_token_reuse_rejected(client):
    """Token rotation: reusing an old refresh token must be rejected."""
    reg = await client.post("/auth/register", json={"email": "reuse@example.com", "password": STRONG_PASSWORD})
    original_token = reg.json()["refresh_token"]

    # Use the token once to rotate it
    await client.post("/auth/refresh", json={"refresh_token": original_token})

    # Reusing the original token should fail
    resp = await client.post("/auth/refresh", json={"refresh_token": original_token})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_expired_token_rejected(client):
    """Supplying a garbage/invalid refresh token must be rejected."""
    resp = await client.post("/auth/refresh", json={"refresh_token": "not-a-real-token"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(client):
    reg = await client.post("/auth/register", json={"email": "out@example.com", "password": STRONG_PASSWORD})
    refresh_token = reg.json()["refresh_token"]

    resp = await client.post("/auth/logout", json={"refresh_token": refresh_token})
    assert resp.status_code == 204

    # Token should now be revoked
    resp2 = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp2.status_code == 401
