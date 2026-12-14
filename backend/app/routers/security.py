from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.core.deps import get_current_user, require_admin
from app.models.user import User
from app.models.ip_block import IPBlock, Redirect
from app.models.domain import Domain
from app.services import security_service

router = APIRouter(prefix="/security", tags=["security"])


class BlockIPRequest(BaseModel):
    ip_address: str
    reason: Optional[str] = None


class RedirectCreate(BaseModel):
    domain_id: int
    source_path: str
    destination_url: str
    redirect_type: int = 301


class HotlinkProtection(BaseModel):
    domain_id: int
    allowed_domains: list[str]


class PasswordProtection(BaseModel):
    domain_id: int
    directory: str
    username: str
    password: str


# --- IP Blocker ---

@router.get("/blocked-ips")
async def list_blocked_ips(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = select(IPBlock).where(IPBlock.user_id == current_user.id, IPBlock.is_active == True)
    result = await db.execute(q)
    return result.scalars().all()


@router.post("/blocked-ips")
async def block_ip(
    payload: BlockIPRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    block = IPBlock(user_id=current_user.id, ip_address=payload.ip_address, reason=payload.reason)
    db.add(block)
    await db.commit()
    security_service.block_ip(payload.ip_address)
    await db.refresh(block)
    return block


@router.delete("/blocked-ips/{block_id}")
async def unblock_ip(
    block_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(IPBlock).where(IPBlock.id == block_id, IPBlock.user_id == current_user.id))
    block = result.scalar_one_or_none()
    if not block:
        raise HTTPException(404, "Block not found")
    security_service.unblock_ip(block.ip_address)
    block.is_active = False
    await db.commit()
    return {"message": "Unblocked"}


# --- Fail2ban ---

@router.get("/fail2ban")
async def fail2ban_status(_: User = Depends(require_admin)):
    return security_service.get_fail2ban_status()


@router.get("/fail2ban/{jail}")
async def jail_status(jail: str, _: User = Depends(require_admin)):
    return security_service.get_jail_status(jail)


@router.post("/fail2ban/{jail}/ban")
async def ban_ip(jail: str, payload: BlockIPRequest, _: User = Depends(require_admin)):
    security_service.fail2ban_ban_ip(jail, payload.ip_address)
    return {"message": f"Banned {payload.ip_address} in {jail}"}


@router.post("/fail2ban/{jail}/unban")
async def unban_ip(jail: str, payload: BlockIPRequest, _: User = Depends(require_admin)):
    security_service.fail2ban_unban_ip(jail, payload.ip_address)
    return {"message": f"Unbanned {payload.ip_address} from {jail}"}


# --- ModSecurity ---

@router.get("/modsecurity")
async def modsecurity_status(_: User = Depends(require_admin)):
    return security_service.get_modsecurity_status()


# --- Hotlink Protection ---

@router.post("/hotlink-protection")
async def set_hotlink_protection(
    payload: HotlinkProtection,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")
    security_service.add_hotlink_protection(domain.domain_name, payload.allowed_domains)
    return {"message": "Hotlink protection enabled"}


# --- Password Protection ---

@router.post("/password-protect")
async def password_protect(
    payload: PasswordProtection,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")
    full_dir = f"{domain.document_root}/{payload.directory}".rstrip("/")
    security_service.add_password_protection(full_dir, payload.username, payload.password)
    return {"message": "Password protection added"}


# --- Redirects ---

@router.get("/redirects")
async def list_redirects(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Redirect).where(Redirect.user_id == current_user.id))
    return result.scalars().all()


@router.post("/redirects")
async def create_redirect(
    payload: RedirectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")

    redirect = Redirect(
        user_id=current_user.id,
        domain_id=payload.domain_id,
        source_path=payload.source_path,
        destination_url=payload.destination_url,
        redirect_type=payload.redirect_type,
    )
    db.add(redirect)
    await db.commit()
    await db.refresh(redirect)
    return redirect


@router.delete("/redirects/{redirect_id}")
async def delete_redirect(
    redirect_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Redirect).where(Redirect.id == redirect_id, Redirect.user_id == current_user.id))
    redirect = result.scalar_one_or_none()
    if not redirect:
        raise HTTPException(404, "Redirect not found")
    await db.delete(redirect)
    await db.commit()
    return {"message": "Deleted"}
