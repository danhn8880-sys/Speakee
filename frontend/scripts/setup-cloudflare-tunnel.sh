#!/bin/bash

# Script tự động setup Cloudflare Tunnel cho English AI PWA
# Usage: ./setup-cloudflare-tunnel.sh

set -e

echo "🚀 English AI PWA - Cloudflare Tunnel Setup"
echo "=========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if cloudflared is installed
if ! command -v cloudflared &> /dev/null; then
    echo -e "${RED}❌ cloudflared chưa được cài đặt!${NC}"
    echo ""
    echo "Cài đặt cloudflared:"
    echo ""
    echo "macOS:"
    echo "  brew install cloudflared"
    echo ""
    echo "Linux (Ubuntu/Debian):"
    echo "  wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb"
    echo "  sudo dpkg -i cloudflared-linux-amd64.deb"
    echo ""
    exit 1
fi

echo -e "${GREEN}✅ cloudflared đã cài đặt${NC}"
echo ""

# Get tunnel name
read -p "Nhập tên tunnel (mặc định: english-ai): " TUNNEL_NAME
TUNNEL_NAME=${TUNNEL_NAME:-english-ai}

# Get hostname
read -p "Nhập hostname (vd: app.yourdomain.com): " HOSTNAME
if [ -z "$HOSTNAME" ]; then
    echo -e "${RED}❌ Hostname không được để trống!${NC}"
    exit 1
fi

# Get port
read -p "Nhập port local app (mặc định: 3000): " PORT
PORT=${PORT:-3000}

echo ""
echo "================================"
echo "Tunnel name: $TUNNEL_NAME"
echo "Hostname: $HOSTNAME"
echo "Local port: $PORT"
echo "================================"
echo ""

read -p "Tiếp tục? (y/n): " CONFIRM
if [ "$CONFIRM" != "y" ]; then
    echo "Hủy bỏ."
    exit 0
fi

echo ""
echo "Step 1: Login Cloudflare..."
cloudflared tunnel login

echo ""
echo "Step 2: Tạo tunnel..."
cloudflared tunnel create $TUNNEL_NAME

# Get tunnel ID
TUNNEL_ID=$(cloudflared tunnel list | grep $TUNNEL_NAME | awk '{print $1}')
echo -e "${GREEN}✅ Tunnel ID: $TUNNEL_ID${NC}"

echo ""
echo "Step 3: Tạo config file..."

# Get credentials file path
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    CONFIG_DIR="$HOME/.cloudflared"
    CRED_FILE="$CONFIG_DIR/$TUNNEL_ID.json"
else
    # Linux
    CONFIG_DIR="$HOME/.cloudflared"
    CRED_FILE="$CONFIG_DIR/$TUNNEL_ID.json"
fi

# Create config file
cat > $CONFIG_DIR/config.yml << EOF
tunnel: $TUNNEL_NAME
credentials-file: $CRED_FILE

ingress:
  - hostname: $HOSTNAME
    service: http://localhost:$PORT
  - service: http_status:404
EOF

echo -e "${GREEN}✅ Config file đã tạo: $CONFIG_DIR/config.yml${NC}"

echo ""
echo "Step 4: Config DNS..."
cloudflared tunnel route dns $TUNNEL_NAME $HOSTNAME

echo ""
echo -e "${GREEN}✅ Setup hoàn tất!${NC}"
echo ""
echo "================================"
echo "🎉 Next Steps:"
echo "================================"
echo ""
echo "1. Build app:"
echo "   npm run build"
echo ""
echo "2. Start local server (chọn 1 trong các cách):"
echo ""
echo "   Option A - http-server:"
echo "   npm install -g http-server"
echo "   cd dist && http-server -p $PORT"
echo ""
echo "   Option B - serve:"
echo "   npm install -g serve"
echo "   serve -s dist -l $PORT"
echo ""
echo "3. (Trong terminal khác) Chạy tunnel:"
echo "   cloudflared tunnel run $TUNNEL_NAME"
echo ""
echo "4. Hoặc cài như service (auto-start):"
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "   sudo cloudflared service install"
    echo "   sudo launchctl start com.cloudflare.cloudflared"
else
    echo "   sudo cloudflared service install"
    echo "   sudo systemctl start cloudflared"
    echo "   sudo systemctl enable cloudflared"
fi
echo ""
echo "5. Truy cập: https://$HOSTNAME"
echo ""
echo "================================"
echo "📚 Docs:"
echo "================================"
echo "Xem hướng dẫn chi tiết: SELF_HOST_CLOUDFLARE.md"
echo ""
echo "Check status:"
echo "  cloudflared tunnel list"
echo "  cloudflared tunnel info $TUNNEL_NAME"
echo ""
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo "View logs:"
    echo "  sudo journalctl -u cloudflared -f"
    echo ""
fi
echo "🎊 Done!"

