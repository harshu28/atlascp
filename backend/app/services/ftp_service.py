import os
import subprocess
from app.config import settings

PROFTPD_PASSWD = "/etc/proftpd/ftpd.passwd"
PROFTPD_SHADOW = "/etc/proftpd/ftpd.shadow"


def create_ftp_user(username: str, password: str, directory: str):
    os.makedirs(directory, exist_ok=True)
    result = subprocess.run(
        ["ftpasswd", "--passwd", f"--file={PROFTPD_PASSWD}",
         "--name", username, "--uid", "33", "--gid", "33",
         "--home", directory, "--shell", "/bin/false",
         "--stdin"],
        input=f"{password}\n{password}\n",
        capture_output=True, text=True
    )
    if result.returncode != 0:
        cmd = ["htpasswd", "-b", "-c" if not os.path.exists(PROFTPD_PASSWD) else "", PROFTPD_PASSWD, username, password]
        subprocess.run([x for x in cmd if x], capture_output=True)
    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)


def delete_ftp_user(username: str):
    if not os.path.exists(PROFTPD_PASSWD):
        return
    with open(PROFTPD_PASSWD, "r") as f:
        lines = f.readlines()
    with open(PROFTPD_PASSWD, "w") as f:
        f.writelines(line for line in lines if not line.startswith(username + ":"))
    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)


def change_ftp_password(username: str, new_password: str):
    subprocess.run(
        ["ftpasswd", "--passwd", f"--file={PROFTPD_PASSWD}",
         "--name", username, "--change-password", "--stdin"],
        input=f"{new_password}\n{new_password}\n",
        capture_output=True, text=True
    )
    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)
