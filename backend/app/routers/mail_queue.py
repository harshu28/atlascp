import subprocess
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.deps import require_admin
from app.models.user import User

router = APIRouter(prefix="/mail-queue", tags=["Mail Queue"])

def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()

class QueueAction(BaseModel):
    queue_id: str

@router.get("/")
async def get_queue(_: User = Depends(require_admin)):
    ok, out, _ = _run("mailq 2>/dev/null || postqueue -p 2>/dev/null")
    messages = []
    current = {}
    for line in out.splitlines():
        if line and line[0].isalnum() and len(line.split()) > 3:
            parts = line.split()
            current = {"queue_id": parts[0].rstrip("*!"), "size": parts[1],
                       "arrival": f"{parts[2]} {parts[3]}", "sender": parts[-1]}
        elif line.startswith(" ") and current:
            current["recipient"] = line.strip()
            messages.append({**current})
            current = {}
    return {"count": len(messages), "messages": messages}

@router.post("/flush")
async def flush_queue(_: User = Depends(require_admin)):
    ok, out, err = _run("postqueue -f 2>&1")
    return {"success": ok, "output": out + err}

@router.delete("/all")
async def delete_all(_: User = Depends(require_admin)):
    ok, out, err = _run("postsuper -d ALL 2>&1")
    return {"success": ok, "output": out + err}

@router.delete("/{queue_id}")
async def delete_message(queue_id: str, _: User = Depends(require_admin)):
    if not queue_id.isalnum(): return {"error": "Invalid queue ID"}
    ok, out, err = _run(f"postsuper -d {queue_id} 2>&1")
    return {"success": ok, "output": out + err}

@router.post("/{queue_id}/retry")
async def retry_message(queue_id: str, _: User = Depends(require_admin)):
    if not queue_id.isalnum(): return {"error": "Invalid queue ID"}
    ok, out, err = _run(f"postqueue -i {queue_id} 2>&1")
    return {"success": ok, "output": out + err}

@router.get("/stats")
async def queue_stats(_: User = Depends(require_admin)):
    ok, out, _ = _run("postqueue -p 2>/dev/null | tail -1")
    deferred_ok, deferred, _ = _run("postqueue -p 2>/dev/null | grep -c 'Deferred' || echo 0")
    return {"summary": out, "deferred": deferred.strip()}
