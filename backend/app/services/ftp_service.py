import os
import crypt
import subprocess

PROFTPD_PASSWD = "/etc/proftpd/ftpd.passwd"
VMAIL_UID = 33  # www-data uid as fallback; set to actual ftp uid if available


def _ftp_uid_gid():
    """Return uid/gid to use for FTP virtual users."""
    try:
        import pwd
        pw = pwd.getpwnam("www-data")
        return pw.pw_uid, pw.pw_gid
    except KeyError:
        return 33, 33


def _hash_password(password: str) -> str:
    """Hash password with SHA-512 crypt — never passed as a process argument."""
    return crypt.crypt(password, crypt.mksalt(crypt.METHOD_SHA512))


def _ensure_proftpd_file():
    if not os.path.exists(PROFTPD_PASSWD):
        os.makedirs(os.path.dirname(PROFTPD_PASSWD), exist_ok=True)
        open(PROFTPD_PASSWD, "a").close()
        os.chmod(PROFTPD_PASSWD, 0o640)


def create_ftp_user(username: str, password: str, directory: str):
    os.makedirs(directory, exist_ok=True)
    uid, gid = _ftp_uid_gid()
    hashed = _hash_password(password)
    _ensure_proftpd_file()

    # remove any existing entry for this user
    _remove_user_from_file(username)

    # passwd file format: user:hash:uid:gid:comment:home:shell
    with open(PROFTPD_PASSWD, "a") as f:
        f.write(f"{username}:{hashed}:{uid}:{gid}:FTP User:{directory}:/bin/false\n")

    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)


def delete_ftp_user(username: str):
    _remove_user_from_file(username)
    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)


def change_ftp_password(username: str, new_password: str):
    if not os.path.exists(PROFTPD_PASSWD):
        return
    hashed = _hash_password(new_password)
    with open(PROFTPD_PASSWD) as f:
        lines = f.readlines()
    new_lines = []
    for line in lines:
        if line.startswith(username + ":"):
            parts = line.strip().split(":")
            parts[1] = hashed
            new_lines.append(":".join(parts) + "\n")
        else:
            new_lines.append(line)
    with open(PROFTPD_PASSWD, "w") as f:
        f.writelines(new_lines)
    subprocess.run(["systemctl", "reload", "proftpd"], capture_output=True)


def _remove_user_from_file(username: str):
    if not os.path.exists(PROFTPD_PASSWD):
        return
    with open(PROFTPD_PASSWD) as f:
        lines = f.readlines()
    with open(PROFTPD_PASSWD, "w") as f:
        f.writelines(l for l in lines if not l.startswith(username + ":"))
