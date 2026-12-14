import subprocess
import os
import shutil
from app.config import settings


def _run(cmd: list[str], check=True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def create_system_user(username: str, password: str, home_dir: str):
    _run(["useradd", "-m", "-d", home_dir, "-s", "/bin/false", username])
    proc = subprocess.run(["chpasswd"], input=f"{username}:{password}", text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"chpasswd failed: {proc.stderr}")


def delete_system_user(username: str):
    _run(["userdel", "-r", username], check=False)


def create_web_root(domain: str, username: str) -> str:
    path = os.path.join(settings.web_root, domain, "public_html")
    os.makedirs(path, exist_ok=True)
    # Try to chown to the system user; fall back to www-data if the user has no system account
    import pwd
    try:
        pwd.getpwnam(username)
        owner = f"{username}:{username}"
    except KeyError:
        owner = "www-data:www-data"
    index = os.path.join(path, "index.html")
    if not os.path.exists(index):
        with open(index, "w") as f:
            f.write(f"<h1>Welcome to {domain}</h1><p>Hosted on AtlasCP</p>")
    _run(["chown", "-R", owner, os.path.join(settings.web_root, domain)], check=False)
    return path


def delete_web_root(domain: str):
    path = os.path.join(settings.web_root, domain)
    if os.path.exists(path):
        shutil.rmtree(path)


def set_disk_quota(username: str, quota_mb: int):
    blocks = quota_mb * 1024
    _run(["setquota", "-u", username, str(blocks), str(int(blocks * 1.1)), "0", "0", "-a"], check=False)


def list_directory(path: str) -> list[dict]:
    entries = []
    try:
        for entry in os.scandir(path):
            stat = entry.stat()
            entries.append({
                "name": entry.name,
                "is_dir": entry.is_dir(),
                "size": stat.st_size,
                "modified": stat.st_mtime,
            })
    except PermissionError:
        pass
    return sorted(entries, key=lambda x: (not x["is_dir"], x["name"]))
