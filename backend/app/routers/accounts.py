from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.user import User, UserRole
from app.core.deps import get_current_user, require_admin, require_reseller_or_admin
from app.core.security import get_password_hash

router = APIRouter(prefix="/accounts", tags=["Accounts"])


class AccountCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str | None = None
    package_id: int | None = None
    role: UserRole = UserRole.user


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


@router.get("/")
async def list_accounts(db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    if admin.role == UserRole.admin:
        result = await db.execute(select(User))
    else:
        result = await db.execute(select(User).where(User.reseller_id == admin.id))
    return result.scalars().all()


@router.post("/", status_code=201)
async def create_account(body: AccountCreate, db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    existing = await db.execute(select(User).where(User.username == body.username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username taken")

    user = User(
        username=body.username, email=body.email,
        hashed_password=get_password_hash(body.password),
        full_name=body.full_name,
        role=body.role if admin.role == UserRole.admin else UserRole.user,
        package_id=body.package_id,
        reseller_id=admin.id if admin.role == UserRole.reseller else None,
    )
    db.add(user)
    await db.commit()
    return user


@router.post("/{user_id}/suspend")
async def suspend_account(user_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)
    user.is_suspended = True
    await db.commit()
    return {"message": "Account suspended"}


@router.post("/{user_id}/unsuspend")
async def unsuspend_account(user_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)
    user.is_suspended = False
    await db.commit()
    return {"message": "Account unsuspended"}


@router.delete("/{user_id}")
async def delete_account(user_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)
    await db.delete(user)
    await db.commit()
    return {"message": "Account deleted"}
