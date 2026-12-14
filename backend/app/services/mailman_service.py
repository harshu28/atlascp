import subprocess
import os


def create_list(list_name: str, domain: str, admin_email: str, admin_password: str) -> dict:
    full_name = f"{list_name}@{domain}"
    result = subprocess.run(
        ["newlist", "-q", list_name, admin_email, admin_password],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"newlist failed: {result.stderr}")
    _add_to_postfix_aliases(list_name)
    return {"list_name": list_name, "email": full_name}


def delete_list(list_name: str, remove_archive: bool = True):
    args = ["rmlist", list_name]
    if remove_archive:
        args.append("-a")
    subprocess.run(args, capture_output=True)
    _remove_from_postfix_aliases(list_name)


def add_member(list_name: str, email: str):
    subprocess.run(["add_members", "-r", "-", list_name], input=email, text=True, capture_output=True)


def remove_member(list_name: str, email: str):
    subprocess.run(["remove_members", list_name, email], capture_output=True)


def list_members(list_name: str) -> list[str]:
    result = subprocess.run(["list_members", list_name], capture_output=True, text=True)
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def list_lists() -> list[str]:
    result = subprocess.run(["list_lists", "-b"], capture_output=True, text=True)
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _add_to_postfix_aliases(list_name: str):
    aliases_path = "/etc/aliases"
    with open(aliases_path, "a") as f:
        f.write(f"{list_name}: \"|/usr/lib/mailman/mail/mailman post {list_name}\"\n")
        f.write(f"{list_name}-admin: \"|/usr/lib/mailman/mail/mailman admin {list_name}\"\n")
        f.write(f"{list_name}-request: \"|/usr/lib/mailman/mail/mailman request {list_name}\"\n")
        f.write(f"{list_name}-bounces: \"|/usr/lib/mailman/mail/mailman bounces {list_name}\"\n")
    subprocess.run(["newaliases"], capture_output=True)


def _remove_from_postfix_aliases(list_name: str):
    aliases_path = "/etc/aliases"
    if not os.path.exists(aliases_path):
        return
    with open(aliases_path) as f:
        lines = f.readlines()
    with open(aliases_path, "w") as f:
        f.writelines(l for l in lines if f"{list_name}:" not in l)
    subprocess.run(["newaliases"], capture_output=True)
