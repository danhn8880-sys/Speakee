#!/bin/bash

# Script để chạy migration database
# Sử dụng: ./scripts/run_migration.sh

set -e  # Dừng nếu có lỗi

echo "=========================================="
echo "Bắt đầu migration database..."
echo "=========================================="

# Kiểm tra xem container postgres có đang chạy không
if ! docker ps | grep -q "ai-english-db"; then
    echo "Lỗi: Container PostgreSQL không đang chạy!"
    echo "Hãy chạy: docker-compose up -d postgres"
    exit 1
fi

# Lấy thông tin từ .env hoặc sử dụng giá trị mặc định
# Nếu có file .env, load nó
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

POSTGRES_USER=${POSTGRES_USER:-postgres}
POSTGRES_DB=${POSTGRES_DB:-ai_english}

echo "User PostgreSQL: $POSTGRES_USER"
echo "Database hiện tại: $POSTGRES_DB"
echo ""

# Bước 1: Chạy script chính để đổi tên database và tạo users
echo "Bước 1: Đổi tên database và tạo users..."
docker exec -i ai-english-db psql -U "$POSTGRES_USER" -d postgres < scripts/migrate_database.sql

if [ $? -ne 0 ]; then
    echo "Lỗi khi chạy migrate_database.sql"
    exit 1
fi

echo "✓ Đã đổi tên database và tạo users"
echo ""

# Bước 2: Cấp quyền cho user dev trên speakee_dev
echo "Bước 2: Cấp quyền cho user dev trên speakee_dev..."
docker exec -i ai-english-db psql -U "$POSTGRES_USER" -d speakee_dev < scripts/grant_permissions_dev.sql

if [ $? -ne 0 ]; then
    echo "Lỗi khi cấp quyền cho dev"
    exit 1
fi

echo "✓ Đã cấp quyền cho user dev"
echo ""

# Bước 3: Cấp quyền cho user admin trên speakee_prod
echo "Bước 3: Cấp quyền cho user admin trên speakee_prod..."
docker exec -i ai-english-db psql -U "$POSTGRES_USER" -d speakee_prod < scripts/grant_permissions_prod.sql

if [ $? -ne 0 ]; then
    echo "Lỗi khi cấp quyền cho admin"
    exit 1
fi

echo "✓ Đã cấp quyền cho user admin"
echo ""

# Bước 4: Xác nhận kết quả
echo "Bước 4: Xác nhận kết quả..."
docker exec -i ai-english-db psql -U "$POSTGRES_USER" -d postgres <<EOF
SELECT 'Databases:' as info;
SELECT datname FROM pg_database WHERE datname IN ('speakee_dev', 'speakee_prod');
SELECT 'Users:' as info;
SELECT usename FROM pg_user WHERE usename IN ('dev', 'admin');
EOF

echo ""
echo "=========================================="
echo "Migration thành công!"
echo "=========================================="
echo ""
echo "Đã tạo:"
echo "  ✓ Database: speakee_dev (từ ai_english)"
echo "  ✓ Database: speakee_prod"
echo "  ✓ User: dev (password: dev) - chỉ có quyền trên speakee_dev"
echo "  ✓ User: admin (password: admin) - chỉ có quyền trên speakee_prod"
echo ""
echo "Lưu ý quan trọng:"
echo "  1. Hãy đổi password cho user admin trong môi trường production!"
echo "  2. Cập nhật file .env với thông tin database mới nếu cần"
echo ""
