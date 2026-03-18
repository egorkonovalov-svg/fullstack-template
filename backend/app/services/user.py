from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def update_user(db: AsyncSession, user: User, name: str | None) -> User:
    if name is not None:
        user.name = name
    await db.commit()
    await db.refresh(user)
    return user
