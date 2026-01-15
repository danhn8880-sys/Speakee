#!/bin/bash

# Script để purge Cloudflare cache
# Usage: ./purge-cloudflare-cache.sh

echo "🔥 Purging Cloudflare Cache..."
echo ""

# Bạn cần thêm:
# - CLOUDFLARE_ZONE_ID: Zone ID của domain
# - CLOUDFLARE_API_TOKEN: API token với Cache Purge permission

# Uncomment và điền thông tin:
# ZONE_ID="your_zone_id_here"
# API_TOKEN="your_api_token_here"

if [ -z "$ZONE_ID" ] || [ -z "$API_TOKEN" ]; then
    echo "⚠️  Cần setup environment variables:"
    echo ""
    echo "export ZONE_ID='your_zone_id'"
    echo "export API_TOKEN='your_api_token'"
    echo ""
    echo "Hoặc edit script này và uncomment dòng ZONE_ID và API_TOKEN"
    echo ""
    echo "📚 Hướng dẫn:"
    echo "1. Login Cloudflare Dashboard"
    echo "2. Select domain → Overview"
    echo "3. Scroll xuống bên phải → Zone ID"
    echo "4. My Profile → API Tokens → Create Token"
    echo "5. Template: 'Edit zone DNS' hoặc custom với Cache Purge permission"
    echo ""
    echo "Hoặc purge manually:"
    echo "Dashboard → Caching → Purge Everything"
    exit 1
fi

# Purge all cache
curl -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
     -H "Authorization: Bearer $API_TOKEN" \
     -H "Content-Type: application/json" \
     --data '{"purge_everything":true}' | jq '.'

echo ""
echo "✅ Done! Wait 30 seconds cho cache clear hoàn toàn"
echo "🌐 Test: https://english-ai.phuocnguyn.id.vn/"

