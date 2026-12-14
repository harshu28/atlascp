"""
SSH feature limiting — per-user restrictions:
  SFTP-only, restricted shell (rbash), command whitelist, chroot jail,
  IP allowlist, session limits, port-knocking.
"""
import os, subprocess, re, shutil

SSHD_OVERRIDES_DIR = "/etc/ssh/sshd_config.d"
PAM_GOOGLE_AUTH = "/etc/pam.d/sshd"


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


def _reload_sshd():
    _run("sshd -t 2>/dev/null && systemctl reload sshd 2>/dev/null || service ssh reload 2>/dev/null")


def set_sftp_only(username: str, chroot_dir: str = None):
    """Lock user to SFTP only — cannot get a shell."""
    chroot = chroot_dir or f"/home/{username}"
    os.makedirs(SSHD_OVERRIDES_DIR, exist_ok=True)
    conf = f"""Match User {username}
    ForceCommand internal-sftp -l VERBOSE
    ChrootDirectory {chroot}
    AllowTcpForwarding no
    X11Forwarding no
    PermitTTY no
    AllowAgentForwarding no
"""
    with open(os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf"), "w") as f:
        f.write(conf)
    # Chroot dir must be owned by root
    _run(f"chown root:root {chroot} && chmod 755 {chroot}")
    _reload_sshd()
    return {"mode": "sftp_only", "chroot": chroot}


def set_restricted_shell(username: str, allowed_commands: list = None):
    """
    Set restricted shell (rbash) with optional command whitelist.
    allowed_commands: list like ['ls', 'pwd', 'git', 'composer']
    """
    if not os.path.exists("/bin/rbash") and not os.path.exists("/usr/bin/rbash"):
        _run("ln -sf /bin/bash /usr/bin/rbash 2>/dev/null || true")
    _run(f"usermod -s /usr/bin/rbash {username} 2>/dev/null || usermod -s /bin/rbash {username}")
    restricted_bin = f"/home/{username}/.restricted_bin"
    os.makedirs(restricted_bin, exist_ok=True)
    defaults = ["ls", "pwd", "echo", "cat", "grep", "git", "composer", "php", "npm", "node"]
    cmds = allowed_commands or defaults
    for cmd in cmds:
        for path_prefix in ["/usr/bin", "/bin", "/usr/local/bin"]:
            full = os.path.join(path_prefix, cmd)
            if os.path.exists(full):
                link = os.path.join(restricted_bin, cmd)
                if not os.path.exists(link):
                    _run(f"ln -sf {full} {link} 2>/dev/null")
                break
    # Set PATH to only the restricted bin via .bashrc (rbash won't let user change it)
    bashrc = f"/home/{username}/.bashrc_restricted"
    with open(bashrc, "w") as f:
        f.write(f"PATH={restricted_bin}\nexport PATH\n")
    _run(f"chown {username}:{username} {bashrc}")
    return {"mode": "restricted_shell", "allowed_commands": cmds, "restricted_bin": restricted_bin}


def set_shell_access_full(username: str):
    """Restore full shell access."""
    _run(f"usermod -s /bin/bash {username}")
    conf = os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf")
    if os.path.exists(conf):
        os.remove(conf)
    _reload_sshd()
    return {"mode": "full", "username": username}


def set_ip_allowlist(username: str, allowed_ips: list):
    """Allow SSH only from specific IPs for this user."""
    if not allowed_ips:
        set_shell_access_full(username)
        return {"mode": "unrestricted", "username": username}
    ip_list = " ".join(allowed_ips)
    os.makedirs(SSHD_OVERRIDES_DIR, exist_ok=True)
    conf_path = os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf")
    existing = ""
    if os.path.exists(conf_path):
        with open(conf_path) as f:
            existing = f.read()
    # Remove old Match block for this user
    existing = re.sub(rf"Match User {re.escape(username)}.*?(?=Match User|\Z)", "", existing, flags=re.DOTALL)
    block = f"""Match User {username} Address !{",!".join(["0.0.0.0/0"])}
    DenyUsers {username}

Match User {username} Address {ip_list.replace(" ", ",")}
    PasswordAuthentication yes
"""
    with open(conf_path, "w") as f:
        f.write(existing + block)
    _reload_sshd()
    return {"mode": "ip_restricted", "allowed_ips": allowed_ips}


def set_session_limits(username: str, max_sessions: int = 2, max_logins: int = 3):
    """Limit concurrent SSH sessions per user."""
    conf_path = os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf")
    block = f"""Match User {username}
    MaxSessions {max_sessions}
    MaxAuthTries {max_logins}
"""
    existing = ""
    if os.path.exists(conf_path):
        with open(conf_path) as f:
            existing = f.read()
    with open(conf_path, "w") as f:
        f.write(block)
    _reload_sshd()
    return {"max_sessions": max_sessions, "max_auth_tries": max_logins}


def disable_ssh_entirely(username: str):
    """Block SSH login for this user via DenyUsers."""
    conf_path = os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf")
    with open(conf_path, "w") as f:
        f.write(f"DenyUsers {username}\n")
    _reload_sshd()
    return {"mode": "disabled", "username": username}


def enable_port_knocking(sequence: list = None):
    """Install and configure knockd port-knocking."""
    seq = sequence or [7000, 8000, 9000]
    _run("apt-get install -y knockd 2>/dev/null || yum install -y knock-server 2>/dev/null || true")
    conf = f"""[options]
    UseSyslog

[openSSH]
    sequence    = {",".join(str(p) for p in seq)}
    seq_timeout = 10
    command     = /sbin/iptables -A INPUT -s %IP% -p tcp --dport 22 -j ACCEPT
    tcpflags    = syn

[closeSSH]
    sequence    = {",".join(str(p) for p in reversed(seq))}
    seq_timeout = 10
    command     = /sbin/iptables -D INPUT -s %IP% -p tcp --dport 22 -j ACCEPT
    tcpflags    = syn
"""
    with open("/etc/knockd.conf", "w") as f:
        f.write(conf)
    _run("systemctl enable knockd && systemctl restart knockd 2>/dev/null || true")
    return {"enabled": True, "sequence": seq, "note": f"Knock on ports {seq} in order to open SSH"}


def get_user_ssh_config(username: str) -> dict:
    conf_path = os.path.join(SSHD_OVERRIDES_DIR, f"atlascp_{username}.conf")
    if not os.path.exists(conf_path):
        return {"mode": "full", "config": None}
    with open(conf_path) as f:
        content = f.read()
    mode = "custom"
    if "internal-sftp" in content:
        mode = "sftp_only"
    elif "DenyUsers" in content and "Address" not in content:
        mode = "disabled"
    return {"mode": mode, "config": content}
