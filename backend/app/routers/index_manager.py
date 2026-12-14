from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import os
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services.nginx import reload_nginx

router = APIRouter(prefix="/index-manager", tags=["Index Manager"])

NGINX_SITES_AVAILABLE = "/etc/nginx/sites-available"

class IndexSettings(BaseModel):
    domain_id: int
    inherit: bool = False
    no_indexing: bool = False
    standard: bool = False
    fancy: bool = False
    index_files: Optional[list[str]] = None

@router.post("/")
async def set_index(body: IndexSettings, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")

    conf_path = os.path.join(NGINX_SITES_AVAILABLE, domain.domain_name)
    if not os.path.exists(conf_path):
        raise HTTPException(404, "Nginx config not found")

    with open(conf_path) as f:
        content = f.read()

    if body.no_indexing:
        autoindex_line = "    autoindex off;"
    elif body.standard or body.fancy:
        autoindex_line = "    autoindex on;"
    else:
        autoindex_line = ""

    import re
    content = re.sub(r"\n    autoindex [^\n]+;", "", content)
    if autoindex_line:
        content = content.replace("    location / {", f"    location / {{\n{autoindex_line}", 1)

    if body.index_files:
        index_line = "    index " + " ".join(body.index_files) + ";"
        content = re.sub(r"\n    index [^\n]+;", f"\n    {index_line}", content)

    with open(conf_path, "w") as f:
        f.write(content)
    reload_nginx()
    return {"message": "Index settings applied", "domain": domain.domain_name}
