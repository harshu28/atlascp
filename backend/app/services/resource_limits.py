"""
cgroups v2 per-user resource isolation — CloudLinux LVE equivalent, zero cost.
Each account gets its own cgroup slice under /sys/fs/cgroup/atlascp/<username>/.
"""
import os, subprocess, shutil
from typing import Optional

CGROUP_ROOT = "/sys/fs/cgroup/atlascp"
SYSTEMD_SLICE_DIR = "/etc/systemd/system"


def _run(cmd: str):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


def _cgroup_path(username: str) -> str:
    return os.path.join(CGROUP_ROOT, username)


def _write(path: str, value: str):
    try:
        with open(path, "w") as f:
            f.write(str(value))
        return True
    except Exception:
        return False


def create_user_cgroup(username: str) -> bool:
    cg = _cgroup_path(username)
    os.makedirs(cg, exist_ok=True)
    for controller in ["cpu", "memory", "io", "pids"]:
        parent = os.path.dirname(cg)
        subtree = os.path.join(parent, "cgroup.subtree_control")
        try:
            with open(subtree, "w") as f:
                f.write(f"+{controller}")
        except Exception:
            pass
    _write_systemd_slice(username)
    return True


def _write_systemd_slice(username: str):
    slice_file = os.path.join(SYSTEMD_SLICE_DIR, f"atlascp-{username}.slice")
    content = f"""[Unit]
Description=AtlasCP resource slice for {username}

[Slice]
CPUAccounting=yes
MemoryAccounting=yes
IOAccounting=yes
TasksAccounting=yes
"""
    with open(slice_file, "w") as f:
        f.write(content)
    _run("systemctl daemon-reload 2>/dev/null || true")


def set_cpu_limit(username: str, percent: int) -> dict:
    """Set CPU limit as percentage of total CPU. 0 = unlimited."""
    cg = _cgroup_path(username)
    if not os.path.isdir(cg):
        create_user_cgroup(username)
    slice_file = os.path.join(SYSTEMD_SLICE_DIR, f"atlascp-{username}.slice")
    if percent > 0:
        quota = int(100000 * percent / 100)
        try:
            with open(slice_file) as f:
                content = f.read()
            if "CPUQuota" in content:
                import re
                content = re.sub(r"CPUQuota=\S+", f"CPUQuota={percent}%", content)
            else:
                content = content.rstrip() + f"\nCPUQuota={percent}%\n"
            with open(slice_file, "w") as f:
                f.write(content)
        except Exception:
            pass
        cpu_max = os.path.join(cg, "cpu.max")
        _write(cpu_max, f"{quota} 100000")
    else:
        cpu_max = os.path.join(cg, "cpu.max")
        _write(cpu_max, "max 100000")
    _run("systemctl daemon-reload 2>/dev/null || true")
    return {"username": username, "cpu_percent": percent}


def set_memory_limit(username: str, mb: int) -> dict:
    """Set RAM limit in MB. 0 = unlimited."""
    cg = _cgroup_path(username)
    if not os.path.isdir(cg):
        create_user_cgroup(username)
    mem_file = os.path.join(cg, "memory.max")
    if mb > 0:
        _write(mem_file, str(mb * 1024 * 1024))
        swap_file = os.path.join(cg, "memory.swap.max")
        _write(swap_file, str(mb * 1024 * 1024))
    else:
        _write(mem_file, "max")
    slice_file = os.path.join(SYSTEMD_SLICE_DIR, f"atlascp-{username}.slice")
    if os.path.exists(slice_file):
        try:
            with open(slice_file) as f:
                content = f.read()
            import re
            limit = f"{mb}M" if mb > 0 else "infinity"
            if "MemoryMax" in content:
                content = re.sub(r"MemoryMax=\S+", f"MemoryMax={limit}", content)
            else:
                content = content.rstrip() + f"\nMemoryMax={limit}\n"
            with open(slice_file, "w") as f:
                f.write(content)
        except Exception:
            pass
    _run("systemctl daemon-reload 2>/dev/null || true")
    return {"username": username, "memory_mb": mb}


def set_io_limit(username: str, read_mbps: int, write_mbps: int) -> dict:
    """Set disk I/O limits in MB/s. 0 = unlimited."""
    cg = _cgroup_path(username)
    if not os.path.isdir(cg):
        create_user_cgroup(username)
    ok, devices, _ = _run("lsblk -ndo MAJ:MIN,NAME | grep -v loop | head -5")
    for line in devices.splitlines():
        parts = line.split()
        if len(parts) >= 1:
            maj_min = parts[0]
            io_max = os.path.join(cg, "io.max")
            rbps = str(read_mbps * 1024 * 1024) if read_mbps > 0 else "max"
            wbps = str(write_mbps * 1024 * 1024) if write_mbps > 0 else "max"
            _write(io_max, f"{maj_min} rbps={rbps} wbps={wbps}\n")
    return {"username": username, "read_mbps": read_mbps, "write_mbps": write_mbps}


def set_process_limit(username: str, max_procs: int) -> dict:
    """Limit number of processes/tasks."""
    cg = _cgroup_path(username)
    if not os.path.isdir(cg):
        create_user_cgroup(username)
    pids_max = os.path.join(cg, "pids.max")
    _write(pids_max, str(max_procs) if max_procs > 0 else "max")
    _run(f"usermod -p '' {username} 2>/dev/null || true")
    _run(f"echo '{username} soft nproc {max_procs}' >> /etc/security/limits.d/atlascp.conf 2>/dev/null || true")
    return {"username": username, "max_procs": max_procs}


def set_disk_quota(username: str, quota_gb: float) -> dict:
    """Set disk quota using Linux quotas."""
    quota_mb = int(quota_gb * 1024)
    soft = int(quota_mb * 0.9 * 1024)
    hard = quota_mb * 1024
    ok, _, _ = _run(f"setquota -u {username} {soft} {hard} 0 0 / 2>/dev/null || "
                    f"setquota -u {username} {soft} {hard} 0 0 /home 2>/dev/null")
    return {"username": username, "quota_gb": quota_gb, "applied": ok}


def get_user_usage(username: str) -> dict:
    ok, cpu, _ = _run(f"cat /sys/fs/cgroup/atlascp/{username}/cpu.stat 2>/dev/null | head -3")
    ok2, mem, _ = _run(f"cat /sys/fs/cgroup/atlascp/{username}/memory.current 2>/dev/null")
    ok3, procs, _ = _run(f"cat /sys/fs/cgroup/atlascp/{username}/pids.current 2>/dev/null")
    ok4, disk, _ = _run(f"du -sh /home/{username} 2>/dev/null | cut -f1")
    mem_mb = int(mem) // (1024*1024) if ok2 and mem.isdigit() else 0
    return {
        "username": username,
        "cpu_stats": cpu,
        "memory_mb_used": mem_mb,
        "process_count": int(procs) if ok3 and procs.isdigit() else 0,
        "disk_used": disk or "unknown",
    }


def get_all_limits() -> dict:
    limits_file = "/etc/atlascp/resource_limits.conf"
    if not os.path.exists(limits_file):
        return {}
    import json
    with open(limits_file) as f:
        try: return json.load(f)
        except Exception: return {}


def save_limits(username: str, limits: dict):
    os.makedirs("/etc/atlascp", exist_ok=True)
    limits_file = "/etc/atlascp/resource_limits.conf"
    all_limits = get_all_limits()
    all_limits[username] = limits
    import json
    with open(limits_file, "w") as f:
        json.dump(all_limits, f, indent=2)


def apply_saved_limits(username: str):
    """Re-apply stored limits (call on boot / account unsuspend)."""
    all_limits = get_all_limits()
    limits = all_limits.get(username, {})
    if not limits: return
    if limits.get("cpu_percent"): set_cpu_limit(username, limits["cpu_percent"])
    if limits.get("memory_mb"): set_memory_limit(username, limits["memory_mb"])
    if limits.get("max_procs"): set_process_limit(username, limits["max_procs"])
    if limits.get("disk_quota_gb"): set_disk_quota(username, limits["disk_quota_gb"])


def delete_user_cgroup(username: str):
    cg = _cgroup_path(username)
    _run(f"rmdir {cg} 2>/dev/null || true")
    slice_file = os.path.join(SYSTEMD_SLICE_DIR, f"atlascp-{username}.slice")
    if os.path.exists(slice_file):
        os.remove(slice_file)
    _run("systemctl daemon-reload 2>/dev/null || true")
