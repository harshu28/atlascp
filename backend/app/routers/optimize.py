"""Website optimization — gzip/deflate, browser caching, minification headers."""
import os, re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services.nginx import reload_nginx

router = APIRouter(prefix="/optimize", tags=["Website Optimization"])

NGINX_SITES = "/etc/nginx/sites-available"

class OptimizeConfig(BaseModel):
    domain_id: int
    gzip: bool = True
    browser_cache: bool = True
    cache_days: int = 30
    http2_push: bool = False

@router.get("/{domain_id}")
async def get_config(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    conf_path = os.path.join(NGINX_SITES, domain.domain_name)
    gzip = False; cache = False
    if os.path.exists(conf_path):
        with open(conf_path) as f: content = f.read()
        gzip = "gzip on;" in content
        cache = "expires" in content
    return {"domain": domain.domain_name, "gzip": gzip, "browser_cache": cache}

@router.post("/")
async def set_optimization(body: OptimizeConfig, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    _apply_nginx_optimization(domain.domain_name, body)
    return {"message": "Optimization settings applied"}

def _apply_nginx_optimization(domain: str, cfg: OptimizeConfig):
    conf_path = os.path.join(NGINX_SITES, domain)
    if not os.path.exists(conf_path): return
    with open(conf_path) as f: content = f.read()

    content = re.sub(r"\n\s*gzip[^;]+;\n", "\n", content)
    content = re.sub(r"\n\s*gzip_[^\n]+\n", "\n", content)
    content = re.sub(r"\n\s*expires [^\n]+\n", "\n", content)
    content = re.sub(r"\n\s*add_header Cache-Control[^\n]+\n", "\n", content)

    gzip_block = ""
    if cfg.gzip:
        gzip_block = """
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/json application/xml+rss image/svg+xml;
"""
    cache_block = ""
    if cfg.browser_cache:
        cache_block = f"""
    location ~* \\.(jpg|jpeg|png|gif|ico|css|js|woff|woff2|ttf|svg|pdf)$ {{
        expires {cfg.cache_days}d;
        add_header Cache-Control "public, immutable";
    }}
"""
    insertion = gzip_block + cache_block
    content = content.replace("    location / {", insertion + "\n    location / {", 1)
    with open(conf_path, "w") as f: f.write(content)
    reload_nginx()
