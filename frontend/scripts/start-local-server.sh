#!/bin/bash

# Script để start local server cho PWA
# Usage: ./start-local-server.sh [port]

set -e

PORT=${1:-3000}

echo "🚀 Starting English AI PWA Local Server"
echo "========================================"
echo ""

# Check if dist exists
if [ ! -d "dist" ]; then
    echo "❌ Folder 'dist' không tồn tại!"
    echo "Chạy: npm run build"
    exit 1
fi

# Try to find available server
if command -v serve &> /dev/null; then
    echo "✅ Using 'serve'"
    echo "🌐 Server starting at: http://localhost:$PORT"
    echo ""
    serve -s dist -l $PORT
elif command -v http-server &> /dev/null; then
    echo "✅ Using 'http-server'"
    echo "🌐 Server starting at: http://localhost:$PORT"
    echo ""
    cd dist
    http-server -p $PORT -c-1
elif command -v python3 &> /dev/null; then
    echo "✅ Using Python HTTP server"
    echo "🌐 Server starting at: http://localhost:$PORT"
    echo ""
    cd dist
    python3 -m http.server $PORT
elif command -v python &> /dev/null; then
    echo "✅ Using Python HTTP server"
    echo "🌐 Server starting at: http://localhost:$PORT"
    echo ""
    cd dist
    python -m SimpleHTTPServer $PORT
else
    echo "❌ Không tìm thấy server nào!"
    echo ""
    echo "Cài đặt một trong các options sau:"
    echo ""
    echo "Option 1 (Recommended):"
    echo "  npm install -g serve"
    echo "  serve -s dist -l $PORT"
    echo ""
    echo "Option 2:"
    echo "  npm install -g http-server"
    echo "  cd dist && http-server -p $PORT"
    echo ""
    exit 1
fi

