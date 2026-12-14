import subprocess
import os
from app.config import settings

POSTMAP = "/usr/sbin/postmap"
POSTFIX = "/usr/sbin/postfix"
DOVEADM = "/usr/bin/doveadm"


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _reload_postfix():
    _run([POSTFIX, "reload"])


def _reload_dovecot():
    _run(["systemctl", "reload", "dovecot"])


def _ensure_file(path: str):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "a").close()


def get_dovecot_hash(password: str) -> str:
    """Hash password using doveadm — password piped via stdin, never in args."""
    result = _run(
        [DOVEADM, "pw", "-s", "SHA512-CRYPT"],
        input=f"{password}\n{password}\n",
    )
    if result.returncode == 0:
        h = result.stdout.strip()
        # strip the {SHA512-CRYPT} prefix if present
        if h.startswith("{SHA512-CRYPT}"):
            h = h[len("{SHA512-CRYPT}"):]
        return h
    # fallback: use Python's crypt
    import crypt
    return crypt.crypt(password, crypt.mksalt(crypt.METHOD_SHA512))


def add_mail_domain(domain: str):
    _ensure_file(settings.mail_vdomains_file)
    with open(settings.mail_vdomains_file, "r") as f:
        lines = f.read().splitlines()
    if domain not in lines:
        with open(settings.mail_vdomains_file, "a") as f:
            f.write(f"{domain}\n")
    _run([POSTMAP, settings.mail_vdomains_file])
    _reload_postfix()


def remove_mail_domain(domain: str):
    if not os.path.exists(settings.mail_vdomains_file):
        return
    with open(settings.mail_vdomains_file) as f:
        lines = f.readlines()
    with open(settings.mail_vdomains_file, "w") as f:
        f.writelines(l for l in lines if l.strip() != domain)
    _run([POSTMAP, settings.mail_vdomains_file])
    _reload_postfix()


def add_mailbox(email: str, password: str, quota_mb: int = 500):
    domain = email.split("@")[1]
    local = email.split("@")[0]
    maildir = f"/var/mail/vhosts/{domain}/{local}/"
    os.makedirs(maildir, exist_ok=True)

    # chown only if vmail exists
    _run(["chown", "-R", "vmail:vmail", f"/var/mail/vhosts/{domain}"])

    _ensure_file(settings.mail_vmailboxes_file)
    # remove existing entry for this email first
    _filter_file(settings.mail_vmailboxes_file, lambda l: not l.startswith(email + "\t"))
    with open(settings.mail_vmailboxes_file, "a") as f:
        f.write(f"{email}\t{maildir}\n")
    _run([POSTMAP, settings.mail_vmailboxes_file])

    _ensure_file(settings.dovecot_passwd_file)
    hashed = get_dovecot_hash(password)
    # remove existing entry
    _filter_file(settings.dovecot_passwd_file, lambda l: not l.startswith(email + ":"))
    with open(settings.dovecot_passwd_file, "a") as f:
        f.write(f"{email}:{{SHA512-CRYPT}}{hashed}::::::userdb_quota_rule=*:storage={quota_mb}M\n")

    add_mail_domain(domain)
    _reload_postfix()
    _reload_dovecot()


def remove_mailbox(email: str):
    _filter_file(settings.mail_vmailboxes_file, lambda l: not l.startswith(email + "\t"))
    if os.path.exists(settings.mail_vmailboxes_file):
        _run([POSTMAP, settings.mail_vmailboxes_file])
    _filter_file(settings.dovecot_passwd_file, lambda l: not l.startswith(email + ":"))
    _reload_postfix()
    _reload_dovecot()


def change_mailbox_password(email: str, new_password: str):
    if not os.path.exists(settings.dovecot_passwd_file):
        return
    hashed = get_dovecot_hash(new_password)
    _filter_file(settings.dovecot_passwd_file, lambda l: not l.startswith(email + ":"))
    with open(settings.dovecot_passwd_file, "a") as f:
        f.write(f"{email}:{{SHA512-CRYPT}}{hashed}\n")
    _reload_dovecot()


def add_forwarder(source: str, destination: str):
    virtual_aliases = "/etc/postfix/virtual_aliases"
    _ensure_file(virtual_aliases)
    _filter_file(virtual_aliases, lambda l: not l.startswith(source + "\t"))
    with open(virtual_aliases, "a") as f:
        f.write(f"{source}\t{destination}\n")
    _run([POSTMAP, virtual_aliases])
    _reload_postfix()


def remove_forwarder(source: str):
    virtual_aliases = "/etc/postfix/virtual_aliases"
    if not os.path.exists(virtual_aliases):
        return
    _filter_file(virtual_aliases, lambda l: not l.startswith(source + "\t"))
    _run([POSTMAP, virtual_aliases])
    _reload_postfix()


def _filter_file(path: str, keep_line):
    if not os.path.exists(path):
        return
    with open(path) as f:
        lines = f.readlines()
    with open(path, "w") as f:
        f.writelines(l for l in lines if keep_line(l))
