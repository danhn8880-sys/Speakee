#!/bin/bash

# Script để verify deployment trên production
# Usage: ./verify-deployment.sh

echo "🔍 Verifying Deployment..."
echo ""

# Get local build hash
LOCAL_HASH=$(ls dist/assets/index-*.js | grep -o 'index-[^/]*\.js')
echo "📦 Local build: $LOCAL_HASH"

# Get production hash
PROD_HASH=$(curl -s https://english-ai.phuocnguyn.id.vn/ | grep -o "index-[^\"']*\.js" | head -1)
echo "🌐 Production:  $PROD_HASH"

echo ""

if [ "$LOCAL_HASH" == "$PROD_HASH" ]; then
    echo "✅ Production is UP TO DATE!"
    echo ""
    echo "If you still see old version:"
    echo "1. Clear Cloudflare cache (Dashboard → Purge Everything)"
    echo "2. Clear browser cache (Cmd+Shift+R)"
    echo "3. Visit: https://english-ai.phuocnguyn.id.vn/clear-cache.html"
else
    echo "❌ Production is OUTDATED!"
    echo ""
    echo "Solutions:"
    echo "1. Make sure Cloudflare tunnel is running"
    echo "2. Make sure it points to localhost:3000"
    echo "3. Run: npm run deploy"
    echo "4. Wait 30s for tunnel to sync"
    echo "5. Purge Cloudflare cache"
fi

echo ""
echo "🌐 Test URLs:"
echo "Local:      http://localhost:3000"
echo "Production: https://english-ai.phuocnguyn.id.vn"

