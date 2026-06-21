from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.modules.users.schemas import (
    AddressIn, AddressOut, AddressUpdate, ChangePasswordIn, UserOut, UserUpdate
)
from app.modules.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
async def get_me(user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = UserService(db)
    return await svc.get_me(user.id)


@router.patch("/me", response_model=UserOut)
async def update_me(
    data: UserUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    result = await svc.update_me(user.id, data)
    await db.commit()
    return result


@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: ChangePasswordIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    await svc.change_password(user.id, data)
    await db.commit()


@router.get("/me/addresses", response_model=list[AddressOut])
async def list_addresses(
    user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    svc = UserService(db)
    return await svc.list_addresses(user.id)


@router.post("/me/addresses", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
async def add_address(
    data: AddressIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    result = await svc.add_address(user.id, data)
    await db.commit()
    return result


@router.patch("/me/addresses/{address_id}", response_model=AddressOut)
async def update_address(
    address_id: int,
    data: AddressUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    result = await svc.update_address(user.id, address_id, data)
    await db.commit()
    return result


@router.delete("/me/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_address(
    address_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    await svc.delete_address(user.id, address_id)
    await db.commit()


@router.post("/me/addresses/{address_id}/default", response_model=AddressOut)
async def set_default_address(
    address_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = UserService(db)
    result = await svc.set_default_address(user.id, address_id)
    await db.commit()
    return result
