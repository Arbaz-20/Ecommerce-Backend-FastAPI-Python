from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.modules.auth.schemas import RefreshIn, RegisterIn, TokenPair
from app.modules.auth.service import AuthService
from app.modules.users.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterIn, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    user, _ = await svc.register(data.email, data.password, data.full_name)
    await db.commit()
    return user


@router.post("/login", response_model=TokenPair)
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    tokens = await svc.login(form.username, form.password)
    await db.commit()
    return tokens


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshIn, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    tokens = await svc.refresh(data.refresh_token)
    await db.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(data: RefreshIn, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    await svc.logout(data.refresh_token)
    await db.commit()
