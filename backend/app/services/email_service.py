import subprocess
import os
from app.config import settings
from app.core.security import get_password_hash


def _reload_postfix():
    subprocess.run(["postfix", "reload"], capture_output=True)


def _reload_dovecot():
    subprocess.run(["systemctl", "reload", "dovecot"], capture_output=True)


def add_mail_domain(domain: str):
    with open(settings.mail_vdomains_file, "a") as f:
        f.write(f"{domain}\n")
    subprocess.run(["postmap", settings.mail_vdomains_file], capture_output=True)
    _reload_postfix()


def remove_mail_domain(domain: str):
    _filter_file(settings.mail_vdomains_file, lambda line: line.strip() != domain)
    subprocess.run(["postmap", settings.mail_vdomains_file], capture_output=True)
    _reload_postfix()


def add_mailbox(email: str, password: str, quota_mb: int = 500):
    domain = email.split("@")[1]
    maildir = f"/var/mail/vhosts/{domain}/{email.split('@')[0]}/"
    os.makedirs(maildir, exist_ok=True)
    subprocess.run(["chown", "-R", "vmail:vmail", f"/var/mail/vhosts/{domain}"])

    with open(settings.mail_vmailboxes_file, "a") as f:
        f.write(f"{email}\t{maildir}\n")
    subprocess.run(["postmap", settings.mail_vmailboxes_file], capture_output=True)

    with open(settings.dovecot_passwd_file, "a") as f:
        f.write(f"{email}:{{{get_dovecot_hash(password)}}}::::::userdb_quota_rule=*:storage={quota_mb}M\n")
    _reload_postfix()
    _reload_dovecot()


def remove_mailbox(email: str):
    _filter_file(settings.mail_vmailboxes_file, lambda line: not line.startswith(email + "\t"))
    subprocess.run(["postmap", settings.mail_vmailboxes_file], capture_output=True)
    _filter_file(settings.dovecot_passwd_file, lambda line: not line.startswith(email + ":"))
    _reload_postfix()
    _reload_dovecot()


def add_forwarder(source: str, destination: str):
    virtual_aliases = "/etc/postfix/virtual_aliases"
    with open(virtual_aliases, "a") as f:
        f.write(f"{source}\t{destination}\n")
    subprocess.run(["postmap", virtual_aliases], capture_output=True)
    _reload_postfix()


def remove_forwarder(source: str):
    virtual_aliases = "/etc/postfix/virtual_aliases"
    _filter_file(virtual_aliases, lambda line: not line.startswith(source + "\t"))
    subprocess.run(["postmap", virtual_aliases], capture_output=True)
    _reload_postfix()


def get_dovecot_hash(password: str) -> str:
    result = subprocess.run(
        ["doveadm", "pw", "-s", "SHA512-CRYPT", "-p", password],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        return result.stdout.strip().replace("{SHA512-CRYPT}", "")
    return password


def _filter_file(path: str, keep_line):
    if not os.path.exists(path):
        return
    with open(path, "r") as f:
        lines = f.readlines()
    with open(path, "w") as f:
        f.writelines(line for line in lines if keep_line(line))
