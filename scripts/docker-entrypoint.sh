#!/bin/bash
set -e

# Fix permissions for mounted volumes
# Chạy với root để có thể fix quyền
if [ "$(id -u)" = '0' ]; then
    # Fix quyền cho thư mục logs (nếu mount từ host)
    if [ -d /app/logs ]; then
        chown -R appuser:appuser /app/logs 2>/dev/null || true
        chmod -R 755 /app/logs 2>/dev/null || true
    fi
    
    # Fix quyền cho thư mục data
    if [ -d /app/data ]; then
        chown -R appuser:appuser /app/data 2>/dev/null || true
        chmod -R 755 /app/data 2>/dev/null || true
    fi
    
    # Switch to appuser và chạy command
    exec gosu appuser "$@"
else
    # Nếu không phải root, chạy trực tiếp
    exec "$@"
fi

