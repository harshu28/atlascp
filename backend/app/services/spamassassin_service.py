import os
import subprocess

SA_CONF_DIR = "/etc/spamassassin"
SA_LOCAL_CONF = os.path.join(SA_CONF_DIR, "local.cf")


def get_status() -> dict:
    result = subprocess.run(["systemctl", "is-active", "spamassassin"], capture_output=True, text=True)
    return {"active": result.stdout.strip() == "active"}


def enable():
    subprocess.run(["systemctl", "enable", "--now", "spamassassin"], capture_output=True)


def disable():
    subprocess.run(["systemctl", "disable", "--now", "spamassassin"], capture_output=True)


def set_threshold(score: float = 5.0):
    _write_local_cf_key("required_score", str(score))


def set_rewrite_header(value: str = "***SPAM***"):
    _write_local_cf_key("rewrite_header Subject", value)


def _write_local_cf_key(key: str, value: str):
    lines = []
    if os.path.exists(SA_LOCAL_CONF):
        with open(SA_LOCAL_CONF) as f:
            lines = f.readlines()
    base_key = key.split()[0]
    new_lines = [l for l in lines if not l.strip().startswith(base_key)]
    new_lines.append(f"{key} {value}\n")
    with open(SA_LOCAL_CONF, "w") as f:
        f.writelines(new_lines)
    subprocess.run(["systemctl", "reload-or-restart", "spamassassin"], capture_output=True)


def add_whitelist(email: str):
    _write_local_cf_key(f"whitelist_from", email)


def update_rules():
    subprocess.run(["sa-update", "--no-gpg"], capture_output=True)
    subprocess.run(["systemctl", "reload-or-restart", "spamassassin"], capture_output=True)
