"""
Server-level performance tuning — kernel sysctl, network, disk I/O, PHP-FPM, Nginx worker config.
No commercial software needed: everything is Linux kernel + open source.
"""
import subprocess, os
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from app.core.deps import require_admin
from app.models.user import User

router = APIRouter(prefix="/server-tuning", tags=["Server Tuning"])

SYSCTL_CONF = "/etc/sysctl.d/99-atlascp.conf"
LIMITS_CONF = "/etc/security/limits.d/atlascp-global.conf"


def _run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()


NETWORK_TUNE = """# AtlasCP Network Tuning
net.core.rmem_max = 134217728
net.core.wmem_max = 134217728
net.ipv4.tcp_rmem = 4096 87380 134217728
net.ipv4.tcp_wmem = 4096 65536 134217728
net.ipv4.tcp_congestion_control = bbr
net.core.default_qdisc = fq
net.ipv4.tcp_fastopen = 3
net.ipv4.tcp_fin_timeout = 15
net.ipv4.tcp_keepalive_time = 300
net.ipv4.tcp_keepalive_probes = 5
net.ipv4.tcp_keepalive_intvl = 15
net.ipv4.ip_local_port_range = 10000 65000
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 65535
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_tw_reuse = 1
net.ipv4.tcp_no_metrics_save = 1
"""

FS_TUNE = """# AtlasCP FS/VM Tuning
vm.swappiness = 10
vm.dirty_ratio = 15
vm.dirty_background_ratio = 5
vm.vfs_cache_pressure = 50
fs.file-max = 2097152
fs.inotify.max_user_watches = 524288
fs.inotify.max_user_instances = 512
"""

LIMITS_GLOBAL = """# AtlasCP global limits
* soft nofile 1048576
* hard nofile 1048576
root soft nofile 1048576
root hard nofile 1048576
* soft nproc 65536
* hard nproc 65536
"""


@router.get("/current")
async def get_current(_: User = Depends(require_admin)):
    checks = {
        "tcp_bbr_active": "sysctl net.ipv4.tcp_congestion_control 2>/dev/null | grep bbr",
        "bbr_loaded": "lsmod | grep -c tcp_bbr",
        "open_files_limit": "ulimit -n",
        "transparent_hugepages": "cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null",
        "disk_scheduler": "cat /sys/block/sda/queue/scheduler 2>/dev/null || cat /sys/block/vda/queue/scheduler 2>/dev/null",
        "swappiness": "sysctl vm.swappiness 2>/dev/null",
        "nginx_workers": "nginx -T 2>/dev/null | grep worker_processes | head -1",
    }
    results = {}
    for key, cmd in checks.items():
        ok, out, _ = _run(cmd)
        results[key] = out if ok else "unknown"
    return results


@router.post("/apply-network-tuning")
async def apply_network(_: User = Depends(require_admin)):
    _run("modprobe tcp_bbr 2>/dev/null || true")
    with open(SYSCTL_CONF, "w") as f:
        f.write(NETWORK_TUNE + "\n" + FS_TUNE)
    ok, out, err = _run("sysctl -p /etc/sysctl.d/99-atlascp.conf 2>&1")
    return {"success": ok, "output": out + err}


@router.post("/apply-disk-tuning")
async def apply_disk(_: User = Depends(require_admin)):
    tuning_script = """#!/bin/bash
# AtlasCP disk tuning
for disk in /sys/block/sd* /sys/block/vd* /sys/block/nvme*; do
    [ -d "$disk/queue" ] || continue
    # Use mq-deadline for HDDs/NVMe, none for SSDs
    rotational=$(cat $disk/queue/rotational 2>/dev/null || echo 1)
    if [ "$rotational" = "0" ]; then
        echo "none" > $disk/queue/scheduler 2>/dev/null || echo "mq-deadline" > $disk/queue/scheduler 2>/dev/null
        echo 0 > $disk/queue/add_random 2>/dev/null
    else
        echo "mq-deadline" > $disk/queue/scheduler 2>/dev/null
    fi
    # Read-ahead: 2MB for HDDs, 256KB for SSDs
    if [ "$rotational" = "1" ]; then
        echo 4096 > $disk/queue/read_ahead_kb 2>/dev/null
    else
        echo 256 > $disk/queue/read_ahead_kb 2>/dev/null
    fi
done
# Remount with noatime if not already set
mount -o remount,noatime / 2>/dev/null || true
"""
    with open("/usr/local/bin/atlascp-disk-tune.sh", "w") as f:
        f.write(tuning_script)
    _run("chmod +x /usr/local/bin/atlascp-disk-tune.sh")
    ok, out, err = _run("bash /usr/local/bin/atlascp-disk-tune.sh 2>&1")
    _run("echo '@reboot root /usr/local/bin/atlascp-disk-tune.sh' > /etc/cron.d/atlascp-disk-tune")
    return {"success": ok, "output": out + err}


@router.post("/apply-global-limits")
async def apply_limits(_: User = Depends(require_admin)):
    with open(LIMITS_CONF, "w") as f:
        f.write(LIMITS_GLOBAL)
    ok, out, err = _run("systemctl set-property system.slice LimitNOFILE=1048576 2>&1")
    return {"success": True, "output": f"File written. Relogin required for shell limits. {out}"}


@router.post("/disable-transparent-hugepages")
async def disable_thp(_: User = Depends(require_admin)):
    script = """#!/bin/bash
echo never > /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null
echo never > /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null
"""
    with open("/usr/local/bin/atlascp-disable-thp.sh", "w") as f:
        f.write(script)
    _run("chmod +x /usr/local/bin/atlascp-disable-thp.sh")
    ok, out, err = _run("bash /usr/local/bin/atlascp-disable-thp.sh 2>&1")
    _run("echo '@reboot root /usr/local/bin/atlascp-disable-thp.sh' > /etc/cron.d/atlascp-thp")
    return {"success": ok, "output": out + err, "note": "THP disabled (better for MySQL, Redis performance)"}


@router.post("/tune-nginx")
async def tune_nginx(_: User = Depends(require_admin)):
    ok, cores, _ = _run("nproc")
    workers = int(cores) if ok and cores.isdigit() else 4
    conf = f"""# AtlasCP auto-generated performance tuning
worker_processes {workers};
worker_rlimit_nofile 1048576;
events {{
    worker_connections 65535;
    multi_accept on;
    use epoll;
}}
http {{
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    keepalive_requests 1000;
    types_hash_max_size 4096;
    server_tokens off;
    open_file_cache max=10000 inactive=30s;
    open_file_cache_valid 60s;
    open_file_cache_min_uses 2;
    open_file_cache_errors on;
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_comp_level 5;
    gzip_proxied any;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/json application/xml+rss image/svg+xml font/woff font/woff2;
    # Brotli (if module loaded)
    # brotli on;
    # brotli_comp_level 6;
    # brotli_types text/plain text/css application/json application/javascript text/javascript;
    client_max_body_size 100m;
    client_body_buffer_size 128k;
    large_client_header_buffers 4 256k;
    fastcgi_buffer_size 32k;
    fastcgi_buffers 32 32k;
    fastcgi_connect_timeout 300;
    fastcgi_send_timeout 300;
    fastcgi_read_timeout 300;
    proxy_buffer_size 128k;
    proxy_buffers 32 32k;
    proxy_busy_buffers_size 256k;
}}
"""
    with open("/etc/nginx/conf.d/atlascp-performance.conf", "w") as f:
        f.write(conf)
    ok, _, err = _run("nginx -t 2>&1")
    if ok: _run("nginx -s reload 2>&1")
    return {"success": ok, "worker_processes": workers, "error": err if not ok else None}


@router.post("/apply-all")
async def apply_all(_: User = Depends(require_admin)):
    results = {}
    r1 = await apply_network(_)
    results["network"] = r1
    r2 = await apply_disk(_)
    results["disk"] = r2
    r3 = await apply_limits(_)
    results["limits"] = r3
    r4 = await disable_thp(_)
    results["thp"] = r4
    r5 = await tune_nginx(_)
    results["nginx"] = r5
    return {"message": "All performance tuning applied", "results": results}


@router.get("/benchmark")
async def run_benchmark(_: User = Depends(require_admin)):
    checks = {}
    ok, out, _ = _run("dd if=/dev/zero of=/tmp/atlascp_bench bs=1M count=512 conv=fdatasync 2>&1 | tail -1")
    checks["disk_write"] = out
    _run("rm -f /tmp/atlascp_bench")
    ok, out, _ = _run("cat /proc/cpuinfo | grep 'model name' | head -1")
    checks["cpu_model"] = out.split(":")[-1].strip() if ok else "unknown"
    ok, out, _ = _run("free -h | awk 'NR==2{print $2}'")
    checks["total_ram"] = out
    ok, out, _ = _run("df -h / | awk 'NR==2{print $2,$3,$5}'")
    checks["disk_space"] = out
    ok, out, _ = _run("cat /proc/net/sockstat 2>/dev/null | grep TCP")
    checks["tcp_connections"] = out
    return checks
