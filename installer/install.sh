#!/bin/bash
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${BLUE}[AtlasCP]${NC} $1"; }
success() { echo -e "${GREEN}[✓]${NC} $1"; }
warn()    { echo -e "${YELLOW}[!]${NC} $1"; }
error()   { echo -e "${RED}[✗]${NC} $1"; exit 1; }

[[ $EUID -ne 0 ]] && error "Must run as root: sudo bash install.sh"

ATLASCP_DIR="/opt/atlascp"
ATLASCP_USER="atlascp"
DB_NAME="atlascp"
DB_USER="atlascp"
DB_PASS=$(openssl rand -hex 24)
SECRET_KEY=$(openssl rand -hex 32)

echo ""
echo -e "${BLUE}╔═══════════════════════════════╗${NC}"
echo -e "${BLUE}║      AtlasCP Installer        ║${NC}"
echo -e "${BLUE}║   Open Source Control Panel   ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════╝${NC}"
echo ""

read -p "Panel domain (e.g. cp.yourdomain.com): " PANEL_DOMAIN
read -p "Admin username [admin]: " ADMIN_USER; ADMIN_USER=${ADMIN_USER:-admin}
read -s -p "Admin password: " ADMIN_PASS; echo ""
read -p "Admin email: " ADMIN_EMAIL
read -s -p "MySQL root password: " MYSQL_ROOT_PASS; echo ""

info "Updating system packages..."
apt-get update -qq && apt-get upgrade -y -qq

info "Installing dependencies..."
apt-get install -y -qq \
  nginx certbot python3-certbot-nginx python3-certbot-dns-rfc2136 \
  python3.11 python3.11-venv python3.11-dev python3-pip \
  postgresql postgresql-contrib \
  mysql-server \
  proftpd-basic \
  postfix dovecot-core dovecot-imapd dovecot-pop3d dovecot-lmtpd dovecot-sieve \
  opendkim opendkim-tools \
  spamassassin \
  php8.2 php8.2-fpm php8.2-mysql php8.2-curl php8.2-gd php8.2-mbstring php8.2-xml php8.2-zip php8.2-opcache \
  php8.1 php8.1-fpm php8.1-mysql php8.1-curl php8.1-gd php8.1-mbstring \
  php7.4 php7.4-fpm php7.4-mysql php7.4-curl php7.4-gd 2>/dev/null || true \
  nodejs npm \
  redis-server \
  quota quotatool \
  clamav clamav-daemon \
  fail2ban \
  knockd \
  pdns-server pdns-backend-mysql \
  radicale \
  rbenv \
  git curl wget unzip jq \
  acl libpam-google-authenticator \
  htpasswd 2>/dev/null || apt-get install -y -qq apache2-utils

success "Dependencies installed"

info "Setting up PostgreSQL..."
systemctl start postgresql
sudo -u postgres psql -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;" 2>/dev/null || true
success "PostgreSQL configured"

info "Installing AtlasCP backend..."
mkdir -p "$ATLASCP_DIR"
cp -r "$(dirname "$0")/../backend" "$ATLASCP_DIR/"
cp -r "$(dirname "$0")/../frontend" "$ATLASCP_DIR/"

python3.11 -m venv "$ATLASCP_DIR/venv"
"$ATLASCP_DIR/venv/bin/pip" install -q -r "$ATLASCP_DIR/backend/requirements.txt"

read -p "Anthropic API key (for AI Deployer, leave blank to skip): " ANTHROPIC_API_KEY

cat > "$ATLASCP_DIR/backend/.env" <<EOF
APP_NAME=AtlasCP
SECRET_KEY=$SECRET_KEY
DATABASE_URL=postgresql://$DB_USER:$DB_PASS@localhost/$DB_NAME
ASYNC_DATABASE_URL=postgresql+asyncpg://$DB_USER:$DB_PASS@localhost/$DB_NAME
PDNS_API_URL=http://127.0.0.1:8081
PDNS_API_KEY=$(grep -r 'api-key' /etc/powerdns/ 2>/dev/null | head -1 | awk '{print $NF}' || echo "changeme")
ADMIN_EMAIL=$ADMIN_EMAIL
PANEL_DOMAIN=$PANEL_DOMAIN
MYSQL_HOST=localhost
MYSQL_ROOT_PASSWORD=$MYSQL_ROOT_PASS
LETSENCRYPT_EMAIL=$ADMIN_EMAIL
ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY
OLS_ENABLED=false
REDIS_URL=redis://127.0.0.1:6379/0
S3_BUCKET=
S3_ACCESS_KEY=
S3_SECRET_KEY=
S3_REGION=us-east-1
JWT_ACCESS_EXPIRE_MINUTES=60
JWT_REFRESH_EXPIRE_DAYS=30
EOF
success "Backend installed"

info "Building frontend..."
cd "$ATLASCP_DIR/frontend"
npm install -q
npm run build
cd -
success "Frontend built"

info "Creating systemd service..."
cat > /etc/systemd/system/atlascp.service <<EOF
[Unit]
Description=AtlasCP Control Panel
After=network.target postgresql.service

[Service]
Type=exec
User=root
WorkingDirectory=$ATLASCP_DIR/backend
Environment=PATH=$ATLASCP_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$ATLASCP_DIR/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable atlascp
systemctl start atlascp
success "AtlasCP service started"

info "Configuring Nginx..."
cat > /etc/nginx/sites-available/atlascp <<EOF
server {
    listen 80;
    server_name $PANEL_DOMAIN;

    root $ATLASCP_DIR/frontend/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }

    location / {
        try_files \$uri \$uri/ /index.html;
    }
}
EOF
ln -sf /etc/nginx/sites-available/atlascp /etc/nginx/sites-enabled/atlascp
nginx -t && systemctl reload nginx
success "Nginx configured"

info "Installing AtlasCP CLI tool..."
cp "$(dirname "$0")/../cli/atlascp" /usr/local/bin/atlascp
chmod +x /usr/local/bin/atlascp
# Write CLI config
mkdir -p /etc/atlascp
cat > /etc/atlascp/cli.conf <<EOF
{
  "api_base": "http://127.0.0.1:8000/api/v1",
  "atlascp_dir": "$ATLASCP_DIR"
}
EOF
success "CLI tool installed — run: atlascp --help"

info "Setting up cgroups v2 (resource isolation)..."
mkdir -p /sys/fs/cgroup/atlascp 2>/dev/null || true
# Enable cpu/memory/io controllers on the root cgroup
echo "+cpu +memory +io +pids" > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || true
mkdir -p /sys/fs/cgroup/atlascp 2>/dev/null || true
echo "+cpu +memory +io +pids" > /sys/fs/cgroup/atlascp/cgroup.subtree_control 2>/dev/null || true
success "cgroups v2 resource isolation ready"

info "Applying network performance tuning..."
modprobe tcp_bbr 2>/dev/null || true
cat > /etc/sysctl.d/99-atlascp.conf <<'SYSCTL'
net.ipv4.tcp_congestion_control = bbr
net.core.default_qdisc = fq
net.core.rmem_max = 134217728
net.core.wmem_max = 134217728
net.ipv4.tcp_rmem = 4096 87380 134217728
net.ipv4.tcp_wmem = 4096 65536 134217728
net.ipv4.tcp_fastopen = 3
net.ipv4.tcp_fin_timeout = 15
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 65535
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_tw_reuse = 1
vm.swappiness = 10
vm.dirty_ratio = 15
vm.dirty_background_ratio = 5
fs.file-max = 2097152
fs.inotify.max_user_watches = 524288
SYSCTL
sysctl -p /etc/sysctl.d/99-atlascp.conf 2>/dev/null || true
# Disable transparent hugepages
echo never > /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
echo never > /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
# Persist THP disable on boot
cat > /etc/cron.d/atlascp-thp <<'THP'
@reboot root echo never > /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null
@reboot root echo never > /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null
THP
success "Network + kernel performance tuned (BBR, THP off, file limits)"

info "Applying disk I/O tuning..."
for disk in /sys/block/sd* /sys/block/vd* /sys/block/nvme*; do
  [ -d "$disk/queue" ] || continue
  rot=$(cat $disk/queue/rotational 2>/dev/null || echo 1)
  if [ "$rot" = "0" ]; then
    echo "none" > $disk/queue/scheduler 2>/dev/null || echo "mq-deadline" > $disk/queue/scheduler 2>/dev/null
    echo 256 > $disk/queue/read_ahead_kb 2>/dev/null
  else
    echo "mq-deadline" > $disk/queue/scheduler 2>/dev/null
    echo 4096 > $disk/queue/read_ahead_kb 2>/dev/null
  fi
done
success "Disk I/O tuned"

info "Tuning Nginx workers..."
CPU_CORES=$(nproc 2>/dev/null || echo 2)
cat > /etc/nginx/conf.d/atlascp-performance.conf <<NGCONF
worker_processes $CPU_CORES;
worker_rlimit_nofile 1048576;
events {
    worker_connections 65535;
    multi_accept on;
    use epoll;
}
NGCONF
# Global file descriptor limits
cat > /etc/security/limits.d/atlascp-global.conf <<LIMITS
* soft nofile 1048576
* hard nofile 1048576
root soft nofile 1048576
root hard nofile 1048576
LIMITS
nginx -t 2>/dev/null && nginx -s reload 2>/dev/null || true
success "Nginx tuned ($CPU_CORES workers)"

info "Setting up SSH sshd_config.d include..."
grep -q "Include /etc/ssh/sshd_config.d" /etc/ssh/sshd_config 2>/dev/null || \
  echo "Include /etc/ssh/sshd_config.d/*.conf" >> /etc/ssh/sshd_config
mkdir -p /etc/ssh/sshd_config.d
success "SSH config.d ready for per-user restrictions"

info "Configuring disk quotas..."
quotacheck -cugm /home 2>/dev/null || true
quotaon /home 2>/dev/null || true
success "Disk quotas enabled on /home"

info "Running database migrations..."
cd "$ATLASCP_DIR/backend"
"$ATLASCP_DIR/venv/bin/python" -c "
import asyncio
from app.database import engine, Base
import app.models
asyncio.run(engine.run_sync(Base.metadata.create_all))
print('Tables created')
"

info "Creating admin account..."
"$ATLASCP_DIR/venv/bin/python" -c "
import asyncio
from app.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.core.security import get_password_hash

async def create_admin():
    async with AsyncSessionLocal() as db:
        admin = User(username='$ADMIN_USER', email='$ADMIN_EMAIL', hashed_password=get_password_hash('$ADMIN_PASS'), role=UserRole.admin, is_active=True)
        db.add(admin)
        await db.commit()
        print('Admin created')

asyncio.run(create_admin())
"
success "Admin account created"

read -p "Install OpenLiteSpeed as optional high-performance web server? [y/N]: " INSTALL_OLS
if [[ "${INSTALL_OLS,,}" == "y" ]]; then
  info "Installing OpenLiteSpeed..."
  curl -fsSL https://repo.litespeed.sh | bash 2>/dev/null || true
  apt-get install -y openlitespeed lsphp82 lsphp82-common lsphp82-mysql lsphp82-opcache 2>/dev/null || true
  systemctl enable lsws 2>/dev/null || true
  sed -i 's/OLS_ENABLED=false/OLS_ENABLED=true/' "$ATLASCP_DIR/backend/.env"
  success "OpenLiteSpeed installed (admin panel: https://$PANEL_DOMAIN:7080)"
  warn "Change OLS admin password: https://$PANEL_DOMAIN:7080"
fi

echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   AtlasCP installed successfully! 🚀      ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════╝${NC}"
echo ""
echo -e "  Panel URL  : ${BLUE}http://$PANEL_DOMAIN${NC}"
echo -e "  Username   : ${YELLOW}$ADMIN_USER${NC}"
echo -e "  API Docs   : ${BLUE}http://$PANEL_DOMAIN/api/docs${NC}"
echo -e "  CLI tool   : ${YELLOW}atlascp --help${NC}"
echo ""
echo -e "  Performance: TCP BBR ✓  THP off ✓  Nginx tuned ✓  cgroups v2 ✓"
echo ""
warn "Run: atlascp ssl issue $PANEL_DOMAIN    to enable HTTPS"
warn "Run: atlascp tune apply-all             to apply all performance tuning"
warn "Run: atlascp system info                to verify server status"
echo ""
