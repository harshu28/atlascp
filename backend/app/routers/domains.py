import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.models.domain import Domain, SubDomain, PHPVersion
from app.models.ssl_certificate import SSLCertificate, SSLProvider
from app.core.deps import get_current_user
from app.services import nginx, system, powerdns, certbot
from app.config import settings

router = APIRouter(prefix="/domains", tags=["Domains"])


class DomainCreate(BaseModel):
    domain_name: str
    php_version: PHPVersion = PHPVersion.php81
    auto_ssl: bool = False


class SubDomainCreate(BaseModel):
    subdomain: str
    php_version: PHPVersion = PHPVersion.php81
    auto_ssl: bool = False


class ParkedDomainCreate(BaseModel):
    alias_domain: str


async def _provision_ssl(domain_name: str, doc_root: str, php_version: str, domain_id: int, db: AsyncSession):
    """Issue Let's Encrypt cert and upgrade vhost to HTTPS. Runs as background task."""
    try:
        info = certbot.issue_certificate(domain_name, settings.admin_email)
        nginx.enable_ssl(domain_name, doc_root, info["cert_path"], info["key_path"], php_version)

        expiry = certbot.get_expiry_date(domain_name)
        ssl = SSLCertificate(
            domain_id=domain_id,
            provider=SSLProvider.letsencrypt,
            cert_path=info["cert_path"],
            key_path=info["key_path"],
            chain_path=info.get("chain_path", ""),
            expires_at=expiry,
            auto_renew=True,
            is_active=True,
        )
        db.add(ssl)
        await db.commit()
    except Exception:
        pass  # SSL failure is non-fatal; site remains on HTTP until retried


@router.get("/")
async def list_domains(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.user_id == user.id))
    domains = result.scalars().all()
    out = []
    for d in domains:
        ssl_result = await db.execute(select(SSLCertificate).where(SSLCertificate.domain_id == d.id))
        ssl = ssl_result.scalar_one_or_none()
        out.append({**d.__dict__, "ssl_active": ssl.is_active if ssl else False,
                    "ssl_expires": ssl.expires_at if ssl else None})
    return out


@router.post("/", status_code=201)
async def create_domain(
    body: DomainCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    existing = await db.execute(select(Domain).where(Domain.domain_name == body.domain_name))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Domain already exists")

    doc_root = system.create_web_root(body.domain_name, user.username)
    domain = Domain(user_id=user.id, domain_name=body.domain_name,
                    document_root=doc_root, php_version=body.php_version)
    db.add(domain)
    await db.commit()
    await db.refresh(domain)

    nginx.create_vhost(body.domain_name, doc_root, body.php_version.value)

    try:
        powerdns.create_zone(body.domain_name)
    except Exception:
        pass

    if body.auto_ssl:
        background_tasks.add_task(
            _provision_ssl, body.domain_name, doc_root, body.php_version.value, domain.id, db
        )

    return {**domain.__dict__, "ssl_pending": body.auto_ssl, "message": "Domain created. SSL provisioning in background." if body.auto_ssl else "Domain created."}


@router.delete("/{domain_id}")
async def delete_domain(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")

    nginx.delete_vhost(domain.domain_name)
    system.delete_web_root(domain.domain_name)
    try:
        powerdns.delete_zone(domain.domain_name)
        certbot.revoke_certificate(domain.domain_name)
    except Exception:
        pass

    await db.delete(domain)
    await db.commit()
    return {"message": "Domain deleted"}


@router.post("/{domain_id}/retry-ssl")
async def retry_ssl(
    domain_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")
    background_tasks.add_task(
        _provision_ssl, domain.domain_name, domain.document_root, domain.php_version.value, domain.id, db
    )
    return {"message": "SSL provisioning started"}


@router.post("/{domain_id}/parked", status_code=201)
async def create_parked_domain(
    domain_id: int,
    body: ParkedDomainCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Primary domain not found")

    existing = await db.execute(select(Domain).where(Domain.domain_name == body.alias_domain))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Alias domain already exists")

    alias = Domain(
        user_id=user.id, domain_name=body.alias_domain,
        document_root=domain.document_root, php_version=domain.php_version,
        is_active=True
    )
    db.add(alias)
    await db.commit()
    await db.refresh(alias)

    nginx.create_vhost(body.alias_domain, domain.document_root, domain.php_version.value)
    try:
        powerdns.create_zone(body.alias_domain)
    except Exception:
        pass

    return {"message": f"{body.alias_domain} parked to {domain.domain_name}", "alias": alias}


@router.post("/{domain_id}/subdomains", status_code=201)
async def create_subdomain(
    domain_id: int,
    body: SubDomainCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")

    fqdn = f"{body.subdomain}.{domain.domain_name}"
    doc_root = system.create_web_root(fqdn, user.username)
    sub = SubDomain(domain_id=domain.id, subdomain=body.subdomain,
                    document_root=doc_root, php_version=body.php_version)
    db.add(sub)
    await db.commit()
    await db.refresh(sub)

    nginx.create_vhost(fqdn, doc_root, body.php_version.value)

    if body.auto_ssl:
        background_tasks.add_task(
            _provision_ssl, fqdn, doc_root, body.php_version.value, domain.id, db
        )

    return sub


@router.get("/{domain_id}/subdomains")
async def list_subdomains(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(SubDomain).where(SubDomain.domain_id == domain_id))
    return result.scalars().all()


@router.delete("/{domain_id}/subdomains/{sub_id}")
async def delete_subdomain(domain_id: int, sub_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(SubDomain).where(SubDomain.id == sub_id, SubDomain.domain_id == domain_id))
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(404, "Subdomain not found")
    fqdn = f"{sub.subdomain}.{(await db.get(Domain, domain_id)).domain_name}"
    nginx.delete_vhost(fqdn)
    system.delete_web_root(fqdn)
    await db.delete(sub)
    await db.commit()
    return {"message": "Subdomain deleted"}
