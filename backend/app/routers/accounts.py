from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.user import User, UserRole
from app.core.deps import get_current_user, require_admin, require_reseller_or_admin
from app.core.security import get_password_hash, create_access_token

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


def _safe_user(u: User) -> dict:
    return {
        "id": u.id, "username": u.username, "email": u.email,
        "full_name": u.full_name, "role": u.role, "is_active": u.is_active,
        "is_suspended": u.is_suspended, "package_id": u.package_id,
        "created_at": u.created_at,
    }


@router.get("/")
async def list_accounts(db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    if admin.role == UserRole.admin:
        result = await db.execute(select(User))
    else:
        result = await db.execute(select(User).where(User.reseller_id == admin.id))
    return [_safe_user(u) for u in result.scalars().all()]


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
    return _safe_user(user)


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


@router.post("/{user_id}/login-as")
async def login_as_user(user_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_reseller_or_admin)):
    """Generate a short-lived token to log in as another user (impersonation)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Admins can impersonate anyone; resellers can only impersonate their own sub-accounts
    if admin.role.value == "reseller" and user.reseller_id != admin.id:
        raise HTTPException(status_code=403, detail="Not your account")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot impersonate yourself")
    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return {"access_token": token, "username": user.username, "role": user.role.value}


@router.delete("/{user_id}")
async def delete_account(user_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)
    await db.delete(user)
    await db.commit()
    return {"message": "Account deleted"}
