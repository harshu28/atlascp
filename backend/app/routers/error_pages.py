from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import os
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services.nginx import add_error_pages

router = APIRouter(prefix="/error-pages", tags=["Error Pages"])

DEFAULT_PAGES = {
    400: "<h1>400 Bad Request</h1><p>Your request could not be understood.</p>",
    401: "<h1>401 Unauthorized</h1><p>Authentication is required.</p>",
    403: "<h1>403 Forbidden</h1><p>You don't have permission to access this resource.</p>",
    404: "<h1>404 Not Found</h1><p>The page you are looking for does not exist.</p>",
    500: "<h1>500 Internal Server Error</h1><p>Something went wrong on our end.</p>",
    502: "<h1>502 Bad Gateway</h1><p>The server received an invalid response.</p>",
    503: "<h1>503 Service Unavailable</h1><p>The service is temporarily unavailable.</p>",
}

class ErrorPageSet(BaseModel):
    domain_id: int
    code: int
    content: str

@router.get("/{domain_id}")
async def list_error_pages(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    error_dir = os.path.join(domain.document_root, ".error_pages")
    pages = {}
    for code, default in DEFAULT_PAGES.items():
        path = os.path.join(error_dir, f"{code}.html")
        pages[code] = {"code": code, "custom": os.path.exists(path), "default": not os.path.exists(path)}
    return pages

@router.post("/")
async def set_error_page(body: ErrorPageSet, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if body.code not in DEFAULT_PAGES:
        raise HTTPException(400, f"Unsupported error code: {body.code}")
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    error_dir = os.path.join(domain.document_root, ".error_pages")
    os.makedirs(error_dir, exist_ok=True)
    path = os.path.join(error_dir, f"{body.code}.html")
    with open(path, "w") as f:
        f.write(body.content)
    add_error_pages(domain.domain_name, {body.code: f"/.error_pages/{body.code}.html"})
    return {"message": f"{body.code} error page set"}

@router.delete("/{domain_id}/{code}")
async def reset_error_page(domain_id: int, code: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    path = os.path.join(domain.document_root, ".error_pages", f"{code}.html")
    if os.path.exists(path):
        os.remove(path)
    return {"message": f"Reset {code} to default"}
