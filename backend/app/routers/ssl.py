from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.user import User
from app.models.domain import Domain
from app.models.ssl_certificate import SSLCertificate, SSLProvider
from app.core.deps import get_current_user
from app.services import certbot, nginx

router = APIRouter(prefix="/ssl", tags=["SSL"])


@router.post("/{domain_id}/issue")
async def issue_ssl(domain_id: int, background_tasks: BackgroundTasks,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(status_code=404)

    ssl_result = await db.execute(select(SSLCertificate).where(SSLCertificate.domain_id == domain_id))
    existing = ssl_result.scalar_one_or_none()

    try:
        paths = certbot.issue_certificate(domain.domain_name, user.email)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    if existing:
        existing.cert_path = paths["cert_path"]
        existing.key_path = paths["key_path"]
        existing.chain_path = paths["chain_path"]
        existing.is_active = True
        cert = existing
    else:
        cert = SSLCertificate(
            domain_id=domain_id,
            provider=SSLProvider.letsencrypt,
            cert_path=paths["cert_path"],
            key_path=paths["key_path"],
            chain_path=paths["chain_path"],
            is_active=True,
        )
        db.add(cert)

    await db.commit()
    nginx.enable_ssl(domain.domain_name, domain.document_root, paths["cert_path"], paths["key_path"], domain.php_version.value)
    return {"message": "SSL certificate issued", "domain": domain.domain_name}


@router.get("/{domain_id}")
async def get_ssl_status(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404)
    ssl_result = await db.execute(select(SSLCertificate).where(SSLCertificate.domain_id == domain_id))
    cert = ssl_result.scalar_one_or_none()
    if not cert:
        return {"has_ssl": False}
    expiry = certbot.get_expiry_date(cert.cert_path.split("/")[-2]) if cert.cert_path else None
    return {"has_ssl": cert.is_active, "expires_at": expiry, "provider": cert.provider}


@router.delete("/{domain_id}/revoke")
async def revoke_ssl(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(status_code=404)
    ssl_result = await db.execute(select(SSLCertificate).where(SSLCertificate.domain_id == domain_id))
    cert = ssl_result.scalar_one_or_none()
    if cert:
        certbot.revoke_certificate(domain.domain_name)
        await db.delete(cert)
        await db.commit()
    nginx.create_vhost(domain.domain_name, domain.document_root, domain.php_version.value)
    return {"message": "SSL revoked"}
