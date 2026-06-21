from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


class CurrentUser:
    def __init__(self, id: int, role: str):
        self.id = id
        self.role = role

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


async def get_current_user(token: str | None = Depends(oauth2_scheme)) -> CurrentUser:
    if not token:
        raise UnauthorizedError()
    try:
        payload = decode_token(token)
    except ValueError as e:
        raise UnauthorizedError(str(e))
    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")
    sub = payload.get("sub")
    role = payload.get("role")
    if not sub or not role:
        raise UnauthorizedError("Invalid token payload")
    return CurrentUser(id=int(sub), role=role)


async def get_optional_user(token: str | None = Depends(oauth2_scheme)) -> CurrentUser | None:
    if not token:
        return None
    try:
        return await get_current_user(token)
    except UnauthorizedError:
        return None


async def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if not user.is_admin:
        raise ForbiddenError("Admin access required")
    return user


DbSession = AsyncSession
