import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from jwt.exceptions import PyJWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.main import limiter
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    SocialAuthRequest,
    TokenResponse,
)
from app.services.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    revoke_refresh_token,
    rotate_refresh_token,
    verify_password,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("3/minute")
async def register(request: Request, body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Unable to create account")

    user = User(email=body.email, name=body.name, hashed_password=hash_password(body.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=await create_refresh_token(db, user.id),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(request: Request, body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=await create_refresh_token(db, user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("10/minute")
async def refresh(request: Request, body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        new_refresh, user_id = await rotate_refresh_token(db, body.refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=new_refresh,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: LogoutRequest, db: AsyncSession = Depends(get_db)):
    await revoke_refresh_token(db, body.refresh_token)


@router.post("/google", response_model=TokenResponse)
@limiter.limit("5/minute")
async def google_login(request: Request, body: SocialAuthRequest, db: AsyncSession = Depends(get_db)):
    """Exchange Google OAuth code for app JWT tokens."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": body.code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": body.redirect_uri or "",
                "grant_type": "authorization_code",
            },
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange Google code")

    id_token = resp.json().get("id_token")

    try:
        info = google_id_token.verify_oauth2_token(id_token, google_requests.Request(), settings.google_client_id)
    except ValueError as exc:
        logger.warning("Google token verification failed: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid Google token")

    email = info["email"]
    name = info.get("name")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        user = User(email=email, name=name)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=await create_refresh_token(db, user.id),
    )


@router.post("/apple", response_model=TokenResponse)
@limiter.limit("5/minute")
async def apple_login(request: Request, body: SocialAuthRequest, db: AsyncSession = Depends(get_db)):
    """Exchange Apple identity token for app JWT tokens.
    Apple sends an id_token (JWT) directly — decode and verify it."""
    import jwt as pyjwt
    from jwt import PyJWK

    # Fetch Apple's public keys
    async with httpx.AsyncClient() as client:
        keys_resp = await client.get("https://appleid.apple.com/auth/keys")
    keys = keys_resp.json()["keys"]

    # body.code here is Apple's id_token
    try:
        header = pyjwt.get_unverified_header(body.code)
        key_data = next((k for k in keys if k["kid"] == header["kid"]), None)
        if key_data is None:
            raise ValueError("No matching Apple key found")
        jwk = PyJWK(key_data)
        claims = pyjwt.decode(
            body.code,
            jwk.key,
            algorithms=["RS256"],
            audience=settings.apple_client_id,
        )
    except (PyJWTError, ValueError, StopIteration) as exc:
        logger.warning("Apple token verification failed: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid Apple token")

    email = claims.get("email", f"{claims['sub']}@privaterelay.appleid.com")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        user = User(email=email)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=await create_refresh_token(db, user.id),
    )
