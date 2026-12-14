import subprocess, os, socket


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


def get_server_info():
    _, hostname, _ = _run("hostname -f")
    _, kernel, _ = _run("uname -r")
    _, os_ver, _ = _run("lsb_release -ds 2>/dev/null || cat /etc/os-release | head -3")
    _, uptime, _ = _run("uptime -p")
    _, ips, _ = _run("ip -4 addr show | grep -oP '(?<=inet\\s)\\d+\\.\\d+\\.\\d+\\.\\d+' | grep -v 127.0.0.1")
    return {
        "hostname": hostname, "kernel": kernel, "os": os_ver.strip('"'),
        "uptime": uptime, "ip_addresses": ips.splitlines(),
    }


def set_hostname(new_hostname: str):
    ok, _, _ = _run(f"hostnamectl set-hostname {new_hostname}")
    return {"success": ok, "hostname": new_hostname}


def get_service_status():
    services = ["nginx", "mysql", "postfix", "dovecot", "pdns", "proftpd",
                "supervisor", "clamav-daemon", "fail2ban", "atlascp"]
    result = {}
    for s in services:
        ok, out, _ = _run(f"systemctl is-active {s} 2>/dev/null")
        result[s] = {"active": out.strip() == "active"}
    return result


def restart_service(service: str):
    allowed = ["nginx", "mysql", "postfix", "dovecot", "pdns", "proftpd",
               "supervisor", "fail2ban", "atlascp", "clamav-daemon"]
    if service not in allowed:
        return {"error": "Service not allowed"}
    ok, out, err = _run(f"systemctl restart {service}")
    return {"success": ok, "service": service, "error": err if not ok else None}


def get_ip_list():
    _, out, _ = _run("ip -4 addr show | grep inet | awk '{print $2}' | cut -d/ -f1")
    return [ip for ip in out.splitlines() if ip != "127.0.0.1"]


def get_disk_usage():
    _, out, _ = _run("df -h --output=source,fstype,size,used,avail,pcent,target | tail -n+2")
    rows = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 7:
            rows.append({"device": parts[0], "type": parts[1], "size": parts[2],
                         "used": parts[3], "avail": parts[4], "percent": parts[5],
                         "mount": parts[6]})
    return rows


def suspend_account(username: str):
    ok, _, err = _run(f"usermod -L {username} && usermod -s /sbin/nologin {username}")
    if ok:
        with open(f"/var/atlascp/suspended/{username}", "w") as f:
            f.write("suspended")
    return {"success": ok, "error": err if not ok else None}


def unsuspend_account(username: str):
    ok, _, err = _run(f"usermod -U {username} && usermod -s /bin/bash {username}")
    susp_file = f"/var/atlascp/suspended/{username}"
    if os.path.exists(susp_file):
        os.remove(susp_file)
    return {"success": ok, "error": err if not ok else None}


def is_suspended(username: str) -> bool:
    return os.path.exists(f"/var/atlascp/suspended/{username}")


def get_nginx_config():
    _, out, _ = _run("nginx -T 2>&1 | head -100")
    return {"config": out}


def test_nginx():
    ok, out, err = _run("nginx -t 2>&1")
    return {"valid": ok, "output": out + err}
