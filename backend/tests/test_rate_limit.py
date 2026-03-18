"""Rate limiting tests — verify that auth endpoints return 429 after limit is exceeded."""
import pytest

STRONG_PASSWORD = "Secret123!"


@pytest.mark.asyncio
async def test_login_rate_limit(client):
    """Login endpoint should return 429 after 5 requests per minute."""
    # First register a user
    await client.post("/auth/register", json={"email": "rl@example.com", "password": STRONG_PASSWORD})

    responses = []
    for _ in range(6):
        resp = await client.post("/auth/login", json={"email": "rl@example.com", "password": "wrongPass1"})
        responses.append(resp.status_code)

    assert 429 in responses, f"Expected 429 in responses, got: {responses}"


@pytest.mark.asyncio
async def test_register_rate_limit(client):
    """Register endpoint should return 429 after 3 requests per minute."""
    responses = []
    for i in range(4):
        resp = await client.post(
            "/auth/register",
            json={"email": f"ratelimit{i}@example.com", "password": STRONG_PASSWORD},
        )
        responses.append(resp.status_code)

    assert 429 in responses, f"Expected 429 in responses, got: {responses}"
