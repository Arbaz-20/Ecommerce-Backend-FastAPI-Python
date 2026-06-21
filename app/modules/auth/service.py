import hashlib
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token, create_refresh_token, decode_token
)
from app.modules.auth.schemas import TokenPair
from app.modules.users.models import RefreshToken, User
from app.modules.users.service import UserService


def _hash_refresh(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.users = UserService(db)

    async def register(self, email: str, password: str, full_name: str) -> tuple[User, TokenPair]:
        user = await self.users.create_user(email=email, password=password, full_name=full_name)
        tokens = await self._issue_tokens(user)
        return user, tokens

    async def login(self, email: str, password: str) -> TokenPair:
        user = await self.users.authenticate(email, password)
        return await self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        try:
            payload = decode_token(refresh_token)
        except ValueError as e:
            raise UnauthorizedError(str(e))
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Not a refresh token")

        token_hash = _hash_refresh(refresh_token)
        result = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        stored = result.scalar_one_or_none()
        if not stored or stored.revoked_at is not None:
            raise UnauthorizedError("Refresh token revoked or unknown")
        if stored.expires_at < datetime.utcnow():
            raise UnauthorizedError("Refresh token expired")

        # rotate
        stored.revoked_at = datetime.utcnow()
        user = await self.users.get_me(int(payload["sub"]))
        return await self._issue_tokens(user)

    async def logout(self, refresh_token: str) -> None:
        token_hash = _hash_refresh(refresh_token)
        result = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        stored = result.scalar_one_or_none()
        if stored and stored.revoked_at is None:
            stored.revoked_at = datetime.utcnow()

    async def _issue_tokens(self, user: User) -> TokenPair:
        access = create_access_token(user.id, user.role)
        refresh = create_refresh_token(user.id, user.role)
        rt = RefreshToken(
            user_id=user.id,
            token_hash=_hash_refresh(refresh),
            expires_at=datetime.utcnow()
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        self.db.add(rt)
        await self.db.flush()
        return TokenPair(access_token=access, refresh_token=refresh)
