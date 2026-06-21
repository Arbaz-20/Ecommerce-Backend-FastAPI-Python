from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.security import hash_password, verify_password
from app.modules.users.models import Address, User
from app.modules.users.repository import AddressRepository, UserRepository
from app.modules.users.schemas import AddressIn, AddressUpdate, ChangePasswordIn, UserUpdate


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.users = UserRepository(db)
        self.addresses = AddressRepository(db)

    async def create_user(
        self, email: str, password: str, full_name: str, role: str = "customer"
    ) -> User:
        if await self.users.get_by_email(email):
            raise ConflictError("Email already registered", {"field": "email"})
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role=role,
        )
        return await self.users.create(user)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise ValidationError("Invalid email or password")
        if not user.is_active:
            raise ValidationError("Account is disabled")
        return user

    async def get_me(self, user_id: int) -> User:
        user = await self.users.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", user_id)
        return user

    async def update_me(self, user_id: int, data: UserUpdate) -> User:
        user = await self.get_me(user_id)
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.phone is not None:
            user.phone = data.phone
        return await self.users.update(user)

    async def change_password(self, user_id: int, data: ChangePasswordIn) -> None:
        user = await self.get_me(user_id)
        if not verify_password(data.current_password, user.password_hash):
            raise ValidationError("Current password is incorrect")
        user.password_hash = hash_password(data.new_password)
        await self.users.update(user)

    async def list_addresses(self, user_id: int) -> list[Address]:
        return await self.addresses.list_for_user(user_id)

    async def add_address(self, user_id: int, data: AddressIn) -> Address:
        if data.is_default:
            await self.addresses.clear_default(user_id)
        addr = Address(user_id=user_id, **data.model_dump())
        return await self.addresses.create(addr)

    async def update_address(
        self, user_id: int, address_id: int, data: AddressUpdate
    ) -> Address:
        addr = await self.addresses.get(address_id, user_id)
        if not addr:
            raise NotFoundError("Address", address_id)
        updates = data.model_dump(exclude_unset=True)
        if updates.get("is_default"):
            await self.addresses.clear_default(user_id)
        for k, v in updates.items():
            setattr(addr, k, v)
        await self.db.flush()
        await self.db.refresh(addr)
        return addr

    async def delete_address(self, user_id: int, address_id: int) -> None:
        addr = await self.addresses.get(address_id, user_id)
        if not addr:
            raise NotFoundError("Address", address_id)
        await self.addresses.delete(addr)

    async def set_default_address(self, user_id: int, address_id: int) -> Address:
        addr = await self.addresses.get(address_id, user_id)
        if not addr:
            raise NotFoundError("Address", address_id)
        await self.addresses.clear_default(user_id)
        addr.is_default = True
        await self.db.flush()
        await self.db.refresh(addr)
        return addr
