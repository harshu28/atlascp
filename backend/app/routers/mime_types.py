from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import os
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.models.mime_type import MimeType
from app.services.nginx import reload_nginx

router = APIRouter(prefix="/mime-types", tags=["MIME Types"])

NGINX_SITES_AVAILABLE = "/etc/nginx/sites-available"

class MimeCreate(BaseModel):
    domain_id: int
    extension: str
    mime_type: str

@router.get("/{domain_id}")
async def list_mime(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MimeType).where(MimeType.domain_id == domain_id, MimeType.user_id == user.id))
    return r.scalars().all()

@router.post("/", status_code=201)
async def add_mime(body: MimeCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    mime = MimeType(user_id=user.id, domain_id=body.domain_id,
                    extension=body.extension.lstrip("."), mime_type=body.mime_type)
    db.add(mime); await db.commit(); await db.refresh(mime)
    _apply_mime_to_nginx(domain.domain_name, body.extension.lstrip("."), body.mime_type)
    return mime

@router.delete("/{mime_id}")
async def delete_mime(mime_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MimeType).where(MimeType.id == mime_id, MimeType.user_id == user.id))
    m = r.scalar_one_or_none()
    if not m: raise HTTPException(404, "Not found")
    await db.delete(m); await db.commit()
    return {"message": "Deleted"}

def _apply_mime_to_nginx(domain: str, ext: str, mime: str):
    conf_path = os.path.join(NGINX_SITES_AVAILABLE, domain)
    if not os.path.exists(conf_path): return
    with open(conf_path) as f: content = f.read()
    directive = f'\n    types {{\n        {mime} {ext};\n    }}\n'
    if f"types {{" not in content:
        content = content.replace("    location / {", directive + "\n    location / {", 1)
        with open(conf_path, "w") as f: f.write(content)
    reload_nginx()
