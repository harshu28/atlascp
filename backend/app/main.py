from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import engine, get_db
from app.models import Base
import time
import logging

logger = logging.getLogger("atlascp")

limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

app = FastAPI(
    title="AtlasCP",
    description="Open-source cPanel/WHM-equivalent control panel",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def audit_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        user = getattr(request.state, "user", None)
        logger.info(
            "AUDIT method=%s path=%s status=%d user=%s duration=%.3fs",
            request.method, request.url.path, response.status_code,
            getattr(user, "username", "anonymous"), duration,
        )
    return response

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

# --- Router imports ---
from app.routers import (
    auth, domains, dns, email_routes, databases, ssl, ftp, cron,
    files, packages, accounts, apps, backups, security, monitoring,
    logs, two_factor, audit, api_tokens, ssh_keys, dkim, php_settings,
    mailing_lists, autoresponders, mime_types, index_manager,
    error_pages, postgres_dbs, git_vc, stats, dns_cluster,
    easyapache, remote_mysql, spam, boxtrapper,
    nodejs_apps, python_apps, catchall, email_routing, network_tools,
    malware_scanner, whm, gnupg, ai_deploy,
    # New routers — phase 2
    terminal, wordpress_manager, mail_queue, leech_protection,
    optimize, dnssec, wildcard_ssl, dynamic_dns, caldav,
    ruby_apps, resource_limits, server_tuning, ssh_advanced,
    openlitespeed, cache_manager,
)
from app.routers import server as server_router
from app.routers import resellers as resellers_router

_routers = [
    auth, domains, dns, email_routes, databases, ssl, ftp, cron,
    files, packages, accounts, apps, backups, security, monitoring,
    logs, two_factor, audit, api_tokens, ssh_keys, dkim, php_settings,
    mailing_lists, autoresponders, mime_types, index_manager,
    error_pages, postgres_dbs, git_vc, stats, dns_cluster,
    easyapache, remote_mysql, spam, boxtrapper,
    nodejs_apps, python_apps, catchall, email_routing, network_tools,
    malware_scanner, whm, gnupg, ai_deploy,
    terminal, wordpress_manager, mail_queue, leech_protection,
    optimize, dnssec, wildcard_ssl, dynamic_dns, caldav,
    ruby_apps, resource_limits, server_tuning, ssh_advanced,
    openlitespeed, cache_manager,
    server_router,
    resellers_router,
]

for _r in _routers:
    app.include_router(_r.router, prefix="/api")

@app.get("/api/health", tags=["System"])
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/health", tags=["System"])
async def health_root():
    return {"status": "ok", "version": "1.0.0"}

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("AtlasCP started — all tables ensured")
