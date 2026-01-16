#!/bin/bash
# Forward ports from remote server to localhost
# This script reads configuration from .env file

set -e

# Load environment variables from .env if exists
if [ -f .env ]; then
    # Read SSH_ variables properly handling spaces
    while IFS='=' read -r key value; do
        if [[ $key == SSH_* ]]; then
            export "$key=$value"
        fi
    done < .env
fi

# Default values (can be overridden by .env)
SSH_HOST="${SSH_HOST:-}"
SSH_FORWARD_PORTS="${SSH_FORWARD_PORTS:-6010:localhost:6010 9010:localhost:9010 8003:localhost:8003 8004:localhost:8004 8005:localhost:8005}"

if [ -z "$SSH_HOST" ]; then
    echo "⚠️  SSH_HOST not set in .env, skipping port forwarding"
    echo "   To enable, add to .env:"
    echo "   SSH_HOST=your-server-hostname"
    echo "   SSH_FORWARD_PORTS=6010:localhost:6010 9010:localhost:9010 8000:localhost:8000 8001:localhost:8001 8002:localhost:8002"
    exit 0
fi

# Build SSH command with port forwards
SSH_CMD="ssh -fN -o ServerAliveInterval=60 -o ExitOnForwardFailure=yes"

for port_mapping in $SSH_FORWARD_PORTS; do
    SSH_CMD="$SSH_CMD -L $port_mapping"
done

SSH_CMD="$SSH_CMD $SSH_HOST"

# Check if already forwarding
if pgrep -f "ssh.*$SSH_HOST" > /dev/null 2>&1; then
    echo "✅ Port forwarding already active for $SSH_HOST"
    exit 0
fi

echo "🔗 Starting port forwarding to $SSH_HOST..."
echo "   Ports: $SSH_FORWARD_PORTS"

# First, test SSH connection (with timeout) to see if authentication works
echo "   Testing SSH connection (you may need to enter password)..."
if ! ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new "$SSH_HOST" exit; then
    echo ""
    echo "❌ SSH connection failed!"
    echo "   Possible causes:"
    echo "   - Wrong password"
    echo "   - SSH key not configured for $SSH_HOST"
    echo "   - Server is unreachable"
    echo "   - Cloudflare Access not authenticated"
    echo ""
    echo "   To fix, try:"
    echo "   1. Run: ssh $SSH_HOST (to test manually)"
    echo "   2. Check ~/.ssh/config for IdentityFile"
    echo "   3. Run: cloudflared access login $SSH_HOST"
    exit 1
fi

echo "   SSH connection OK, starting tunnel..."

# Start SSH tunnel in background
$SSH_CMD

if [ $? -eq 0 ]; then
    # Wait a moment and verify tunnel is running
    sleep 1
    if pgrep -f "ssh.*$SSH_HOST" > /dev/null 2>&1; then
        echo "✅ Port forwarding started successfully!"
    else
        echo "❌ SSH tunnel started but died immediately"
        echo "   Check if ports are already in use locally"
        exit 1
    fi
else
    echo "❌ Failed to start port forwarding"
    exit 1
fi
