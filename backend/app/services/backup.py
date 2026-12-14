import os
import tarfile
import subprocess
import shutil
from datetime import datetime

from app.config import settings

BACKUP_DIR = "/var/atlascp/backups"


def _ensure_backup_dir(user_id: int) -> str:
    path = os.path.join(BACKUP_DIR, str(user_id))
    os.makedirs(path, exist_ok=True)
    return path


def create_full_backup(user_id: int, username: str) -> dict:
    backup_dir = _ensure_backup_dir(user_id)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"full_{username}_{ts}.tar.gz"
    path = os.path.join(backup_dir, name)

    web_root = os.path.join(settings.web_root, )
    user_web = [d for d in os.listdir(settings.web_root) if os.path.isdir(os.path.join(settings.web_root, d))]

    with tarfile.open(path, "w:gz") as tar:
        for domain_dir in user_web:
            full = os.path.join(settings.web_root, domain_dir)
            tar.add(full, arcname=f"www/{domain_dir}")

        db_dump = _dump_user_databases(username)
        if db_dump:
            tar.add(db_dump, arcname="databases.sql")
            os.remove(db_dump)

    size = os.path.getsize(path)
    return {"name": name, "file_path": path, "file_size_bytes": size}


def create_files_backup(user_id: int, username: str, domain: str, doc_root: str) -> dict:
    backup_dir = _ensure_backup_dir(user_id)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"files_{domain}_{ts}.tar.gz"
    path = os.path.join(backup_dir, name)

    with tarfile.open(path, "w:gz") as tar:
        if os.path.exists(doc_root):
            tar.add(doc_root, arcname=domain)

    return {"name": name, "file_path": path, "file_size_bytes": os.path.getsize(path)}


def create_db_backup(user_id: int, db_name: str) -> dict:
    backup_dir = _ensure_backup_dir(user_id)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"db_{db_name}_{ts}.sql.gz"
    path = os.path.join(backup_dir, name)

    dump_cmd = ["mysqldump", f"--password={settings.mysql_root_password}", "-u", "root", db_name]
    gzip_cmd = ["gzip", "-c"]

    with open(path, "wb") as out:
        dump = subprocess.Popen(dump_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        gz = subprocess.Popen(gzip_cmd, stdin=dump.stdout, stdout=out)
        dump.stdout.close()
        gz.communicate()

    return {"name": name, "file_path": path, "file_size_bytes": os.path.getsize(path)}


def _dump_user_databases(username: str) -> str | None:
    tmp = f"/tmp/db_dump_{username}.sql"
    result = subprocess.run(
        ["mysqldump", f"--password={settings.mysql_root_password}", "-u", "root",
         "--databases", f"--tables-regex=^{username}_"],
        capture_output=True
    )
    if result.returncode == 0 and result.stdout:
        with open(tmp, "wb") as f:
            f.write(result.stdout)
        return tmp
    return None


def list_backups(user_id: int) -> list[dict]:
    backup_dir = _ensure_backup_dir(user_id)
    entries = []
    for name in os.listdir(backup_dir):
        path = os.path.join(backup_dir, name)
        stat = os.stat(path)
        entries.append({"name": name, "file_path": path, "size_bytes": stat.st_size, "created_at": stat.st_mtime})
    return sorted(entries, key=lambda x: x["created_at"], reverse=True)


def delete_backup(file_path: str):
    if os.path.exists(file_path) and file_path.startswith(BACKUP_DIR):
        os.remove(file_path)


def upload_to_s3(file_path: str, bucket: str, key: str, aws_key: str, aws_secret: str, region: str = "us-east-1") -> str:
    import boto3
    s3 = boto3.client("s3", aws_access_key_id=aws_key, aws_secret_access_key=aws_secret, region_name=region)
    s3.upload_file(file_path, bucket, key)
    return f"s3://{bucket}/{key}"


def restore_files_backup(file_path: str, restore_path: str):
    if os.path.exists(restore_path):
        shutil.rmtree(restore_path)
    os.makedirs(restore_path, exist_ok=True)
    with tarfile.open(file_path, "r:gz") as tar:
        tar.extractall(restore_path)
