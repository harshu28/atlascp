from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.user import User, UserRole
from app.models.reseller_limits import ResellerLimits
from app.models.domain import Domain
from app.models.email_account import EmailAccount
from app.models.database_account import DatabaseAccount
from app.models.ftp_account import FTPAccount
from app.core.deps import get_current_user, require_admin
from app.core.security import get_password_hash

router = APIRouter(prefix="/resellers", tags=["Resellers"])


class ResellerCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str | None = None
    max_accounts: int = 10
    max_domains: int = 20
    max_disk_mb: int = 10240
    max_bandwidth_gb: int = 100
    max_email_accounts: int = 50
    max_databases: int = 20
    max_ftp_accounts: int = 20
    max_subdomains: int = 50
    allow_overselling: bool = False
    allow_shell: bool = False
    allow_ssl: bool = True
    allow_park_domains: bool = True
    allow_addon_domains: bool = True


class LimitsUpdate(BaseModel):
    max_accounts: int | None = None
    max_domains: int | None = None
    max_disk_mb: int | None = None
    max_bandwidth_gb: int | None = None
    max_email_accounts: int | None = None
    max_databases: int | None = None
    max_ftp_accounts: int | None = None
    max_subdomains: int | None = None
    allow_overselling: bool | None = None
    allow_shell: bool | None = None
    allow_ssl: bool | None = None
    allow_park_domains: bool | None = None
    allow_addon_domains: bool | None = None


async def _reseller_stats(db: AsyncSession, reseller: User, limits: ResellerLimits | None) -> dict:
    # Count accounts owned by this reseller
    acc_q = await db.execute(select(func.count(User.id)).where(User.reseller_id == reseller.id))
    account_count = acc_q.scalar() or 0

    # Count domains across all reseller's accounts
    sub_ids_q = await db.execute(select(User.id).where(User.reseller_id == reseller.id))
    sub_ids = [r[0] for r in sub_ids_q.all()]

    domain_count = 0
    email_count = 0
    db_count = 0
    ftp_count = 0

    if sub_ids:
        d_q = await db.execute(select(func.count(Domain.id)).where(Domain.user_id.in_(sub_ids)))
        domain_count = d_q.scalar() or 0
        e_q = await db.execute(select(func.count(EmailAccount.id)).where(EmailAccount.user_id.in_(sub_ids)))
        email_count = e_q.scalar() or 0
        db_q = await db.execute(select(func.count(DatabaseAccount.id)).where(DatabaseAccount.user_id.in_(sub_ids)))
        db_count = db_q.scalar() or 0
        ftp_q = await db.execute(select(func.count(FTPAccount.id)).where(FTPAccount.user_id.in_(sub_ids)))
        ftp_count = ftp_q.scalar() or 0

    return {
        "id": reseller.id,
        "username": reseller.username,
        "email": reseller.email,
        "full_name": reseller.full_name,
        "is_active": reseller.is_active,
        "is_suspended": reseller.is_suspended,
        "created_at": reseller.created_at,
        "usage": {
            "accounts": account_count,
            "domains": domain_count,
            "email_accounts": email_count,
            "databases": db_count,
            "ftp_accounts": ftp_count,
        },
        "limits": {
            "max_accounts": limits.max_accounts if limits else 0,
            "max_domains": limits.max_domains if limits else 0,
            "max_disk_mb": limits.max_disk_mb if limits else 0,
            "max_bandwidth_gb": limits.max_bandwidth_gb if limits else 0,
            "max_email_accounts": limits.max_email_accounts if limits else 0,
            "max_databases": limits.max_databases if limits else 0,
            "max_ftp_accounts": limits.max_ftp_accounts if limits else 0,
            "max_subdomains": limits.max_subdomains if limits else 0,
            "allow_overselling": limits.allow_overselling if limits else False,
            "allow_shell": limits.allow_shell if limits else False,
            "allow_ssl": limits.allow_ssl if limits else True,
            "allow_park_domains": limits.allow_park_domains if limits else True,
            "allow_addon_domains": limits.allow_addon_domains if limits else True,
        } if limits else None,
    }


@router.get("/")
async def list_resellers(db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    result = await db.execute(select(User).where(User.role == UserRole.reseller))
    resellers = result.scalars().all()
    out = []
    for r in resellers:
        lim_q = await db.execute(select(ResellerLimits).where(ResellerLimits.user_id == r.id))
        lim = lim_q.scalar_one_or_none()
        out.append(await _reseller_stats(db, r, lim))
    return out


@router.post("/", status_code=201)
async def create_reseller(body: ResellerCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    existing = await db.execute(select(User).where(User.username == body.username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        username=body.username,
        email=body.email,
        hashed_password=get_password_hash(body.password),
        full_name=body.full_name,
        role=UserRole.reseller,
    )
    db.add(user)
    await db.flush()

    limits = ResellerLimits(
        user_id=user.id,
        max_accounts=body.max_accounts,
        max_domains=body.max_domains,
        max_disk_mb=body.max_disk_mb,
        max_bandwidth_gb=body.max_bandwidth_gb,
        max_email_accounts=body.max_email_accounts,
        max_databases=body.max_databases,
        max_ftp_accounts=body.max_ftp_accounts,
        max_subdomains=body.max_subdomains,
        allow_overselling=body.allow_overselling,
        allow_shell=body.allow_shell,
        allow_ssl=body.allow_ssl,
        allow_park_domains=body.allow_park_domains,
        allow_addon_domains=body.allow_addon_domains,
    )
    db.add(limits)
    await db.commit()
    return await _reseller_stats(db, user, limits)


@router.get("/{reseller_id}")
async def get_reseller(reseller_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    reseller = r_q.scalar_one_or_none()
    if not reseller:
        raise HTTPException(status_code=404, detail="Reseller not found")
    lim_q = await db.execute(select(ResellerLimits).where(ResellerLimits.user_id == reseller_id))
    limits = lim_q.scalar_one_or_none()
    return await _reseller_stats(db, reseller, limits)


@router.put("/{reseller_id}/limits")
async def update_limits(reseller_id: int, body: LimitsUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    if not r_q.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Reseller not found")

    lim_q = await db.execute(select(ResellerLimits).where(ResellerLimits.user_id == reseller_id))
    limits = lim_q.scalar_one_or_none()
    if not limits:
        limits = ResellerLimits(user_id=reseller_id)
        db.add(limits)

    for field, val in body.model_dump(exclude_none=True).items():
        setattr(limits, field, val)
    await db.commit()
    return {"message": "Limits updated"}


@router.post("/{reseller_id}/suspend")
async def suspend_reseller(reseller_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    reseller = r_q.scalar_one_or_none()
    if not reseller:
        raise HTTPException(status_code=404, detail="Reseller not found")
    reseller.is_suspended = True
    # Also suspend all accounts under this reseller
    sub_q = await db.execute(select(User).where(User.reseller_id == reseller_id))
    for sub in sub_q.scalars().all():
        sub.is_suspended = True
    await db.commit()
    return {"message": "Reseller and all sub-accounts suspended"}


@router.post("/{reseller_id}/unsuspend")
async def unsuspend_reseller(reseller_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    reseller = r_q.scalar_one_or_none()
    if not reseller:
        raise HTTPException(status_code=404, detail="Reseller not found")
    reseller.is_suspended = False
    sub_q = await db.execute(select(User).where(User.reseller_id == reseller_id))
    for sub in sub_q.scalars().all():
        sub.is_suspended = False
    await db.commit()
    return {"message": "Reseller and all sub-accounts unsuspended"}


@router.delete("/{reseller_id}")
async def delete_reseller(reseller_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    reseller = r_q.scalar_one_or_none()
    if not reseller:
        raise HTTPException(status_code=404, detail="Reseller not found")
    # Unlink sub-accounts so they're not deleted too
    sub_q = await db.execute(select(User).where(User.reseller_id == reseller_id))
    for sub in sub_q.scalars().all():
        sub.reseller_id = None
    await db.delete(reseller)
    await db.commit()
    return {"message": "Reseller deleted"}


@router.get("/{reseller_id}/accounts")
async def reseller_accounts(reseller_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    r_q = await db.execute(select(User).where(User.id == reseller_id, User.role == UserRole.reseller))
    if not r_q.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Reseller not found")
    result = await db.execute(select(User).where(User.reseller_id == reseller_id))
    users = result.scalars().all()
    return [
        {
            "id": u.id, "username": u.username, "email": u.email,
            "full_name": u.full_name, "is_active": u.is_active,
            "is_suspended": u.is_suspended, "created_at": u.created_at,
        }
        for u in users
    ]
