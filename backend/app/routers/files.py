from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import shutil
import aiofiles

from app.models.user import User
from app.core.deps import get_current_user
from app.config import settings

router = APIRouter(prefix="/files", tags=["Files"])


def _safe_path(user: User, path: str) -> str:
    from app.models.user import UserRole
    # Admin can browse absolute paths; regular users are jailed to web_root
    if user.role == UserRole.admin and os.path.isabs(path):
        return os.path.normpath(path)
    base = settings.web_root
    full = os.path.normpath(os.path.join(base, path.lstrip("/")))
    if not full.startswith(base):
        raise HTTPException(status_code=403, detail="Path not allowed")
    return full


@router.get("/list")
async def list_files(path: str = "/", user: User = Depends(get_current_user)):
    full_path = _safe_path(user, path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404)
    if os.path.isfile(full_path):
        return {"type": "file", "path": path}
    entries = []
    try:
        for entry in os.scandir(full_path):
            stat = entry.stat()
            entries.append({
                "name": entry.name,
                "type": "dir" if entry.is_dir() else "file",
                "size": stat.st_size,
                "modified": stat.st_mtime,
                "permissions": oct(stat.st_mode)[-3:],
            })
    except PermissionError:
        raise HTTPException(status_code=403)
    return {"path": path, "entries": sorted(entries, key=lambda x: (x["type"] != "dir", x["name"]))}


@router.get("/read")
async def read_file(path: str, user: User = Depends(get_current_user)):
    full_path = _safe_path(user, path)
    if not os.path.isfile(full_path):
        raise HTTPException(status_code=404)
    if os.path.getsize(full_path) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large to read in browser (max 2MB)")
    async with aiofiles.open(full_path, "r", errors="replace") as f:
        content = await f.read()
    return {"path": path, "content": content}


class FileSave(BaseModel):
    path: str
    content: str


@router.post("/save")
async def save_file(body: FileSave, user: User = Depends(get_current_user)):
    full_path = _safe_path(user, body.path)
    async with aiofiles.open(full_path, "w") as f:
        await f.write(body.content)
    return {"message": "Saved"}


@router.post("/upload")
async def upload_file(path: str, file: UploadFile = File(...), user: User = Depends(get_current_user)):
    full_path = _safe_path(user, os.path.join(path, file.filename))
    async with aiofiles.open(full_path, "wb") as f:
        content = await file.read()
        await f.write(content)
    return {"message": "Uploaded", "filename": file.filename}


class DeleteRequest(BaseModel):
    path: str


@router.delete("/delete")
async def delete_file(body: DeleteRequest, user: User = Depends(get_current_user)):
    full_path = _safe_path(user, body.path)
    if os.path.isdir(full_path):
        shutil.rmtree(full_path)
    elif os.path.isfile(full_path):
        os.remove(full_path)
    else:
        raise HTTPException(status_code=404)
    return {"message": "Deleted"}


class MkdirRequest(BaseModel):
    path: str


@router.post("/mkdir")
async def make_directory(body: MkdirRequest, user: User = Depends(get_current_user)):
    full_path = _safe_path(user, body.path)
    os.makedirs(full_path, exist_ok=True)
    return {"message": "Directory created"}
