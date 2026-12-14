"""Browser-based terminal via WebSocket (xterm.js compatible)."""
import asyncio, os, pty, fcntl, termios, struct
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from app.core.deps import get_current_user_ws
from app.models.user import User

router = APIRouter(prefix="/terminal", tags=["Terminal"])


@router.websocket("/ws")
async def terminal_ws(websocket: WebSocket, token: str = Query(...)):
    user = await get_current_user_ws(token)
    if not user:
        await websocket.close(code=4001)
        return

    await websocket.accept()

    master_fd, slave_fd = pty.openpty()
    shell = os.environ.get("SHELL", "/bin/bash")

    try:
        pid = os.fork()
    except AttributeError:
        await websocket.send_text("Terminal not supported in this environment.\r\n")
        await websocket.close()
        return

    if pid == 0:
        os.setsid()
        os.close(master_fd)
        fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)
        for fd in (0, 1, 2):
            os.dup2(slave_fd, fd)
        os.close(slave_fd)
        home = f"/home/{user.username}"
        env = {
            "TERM": "xterm-256color",
            "HOME": home,
            "USER": user.username,
            "LOGNAME": user.username,
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "SHELL": shell,
        }
        os.chdir(home if os.path.isdir(home) else "/tmp")
        os.execvpe("su", ["su", "-s", shell, user.username], env)
        os._exit(1)

    os.close(slave_fd)
    loop = asyncio.get_event_loop()

    async def read_pty():
        while True:
            try:
                data = await loop.run_in_executor(None, lambda: os.read(master_fd, 4096))
                await websocket.send_bytes(data)
            except OSError:
                break

    async def write_pty():
        while True:
            try:
                data = await websocket.receive_bytes()
                if data[:6] == b"\x01RESIZE":
                    parts = data[6:].decode().split(",")
                    if len(parts) == 2:
                        rows, cols = int(parts[0]), int(parts[1])
                        winsize = struct.pack("HHHH", rows, cols, 0, 0)
                        fcntl.ioctl(master_fd, termios.TIOCSWINSZ, winsize)
                else:
                    os.write(master_fd, data)
            except (WebSocketDisconnect, Exception):
                break

    try:
        await asyncio.gather(read_pty(), write_pty())
    finally:
        try:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
            os.close(master_fd)
        except Exception:
            pass
