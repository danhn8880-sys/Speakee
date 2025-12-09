#!/bin/bash
# Script dọn dẹp ổ cứng cho dự án English AI

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print section header
print_section() {
    echo ""
    echo -e "${BLUE}════════════════════════════════════════${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}════════════════════════════════════════${NC}"
}

# Function to get size before cleanup
get_size() {
    if [ -d "$1" ]; then
        du -sh "$1" 2>/dev/null | cut -f1 || echo "0"
    else
        echo "0"
    fi
}

# Function to clean directory
clean_dir() {
    local dir=$1
    local desc=$2
    if [ -d "$dir" ]; then
        local size=$(get_size "$dir")
        echo -e "${YELLOW}Cleaning $desc...${NC} (Size: $size)"
        rm -rf "$dir"/* 2>/dev/null || true
        echo -e "${GREEN}✅ Cleaned $desc${NC}"
    else
        echo -e "${YELLOW}⚠️  $desc not found, skipping...${NC}"
    fi
}

echo -e "${GREEN}🧹 Starting disk cleanup for English AI project...${NC}"
echo ""

# Check disk usage before
print_section "📊 Disk Usage Before Cleanup"
df -h / | tail -1
echo ""

# Ask for confirmation
read -p "Do you want to proceed with cleanup? [y/N] " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Cancelled.${NC}"
    exit 0
fi

# 1. Docker cleanup
print_section "🐳 Docker Cleanup"
echo -e "${YELLOW}Cleaning Docker resources...${NC}"

# Show current Docker usage
echo "Current Docker usage:"
docker system df 2>/dev/null || echo "Docker not running or not accessible"

# Clean build cache
echo -e "\n${YELLOW}Cleaning Docker build cache...${NC}"
docker builder prune -af 2>/dev/null || echo "No build cache to clean"

# Clean unused images
echo -e "\n${YELLOW}Cleaning unused Docker images...${NC}"
docker image prune -af 2>/dev/null || echo "No unused images to clean"

# Clean unused containers
echo -e "\n${YELLOW}Cleaning stopped containers...${NC}"
docker container prune -f 2>/dev/null || echo "No stopped containers to clean"

# Clean unused volumes
echo -e "\n${YELLOW}Cleaning unused volumes...${NC}"
docker volume prune -f 2>/dev/null || echo "No unused volumes to clean"

# Clean unused networks
echo -e "\n${YELLOW}Cleaning unused networks...${NC}"
docker network prune -f 2>/dev/null || echo "No unused networks to clean"

echo -e "${GREEN}✅ Docker cleanup completed!${NC}"

# 2. Python cache cleanup
print_section "🐍 Python Cache Cleanup"
echo -e "${YELLOW}Cleaning Python cache files...${NC}"

# Find and clean __pycache__
PYCACHE_COUNT=$(find . -name "__pycache__" -type d 2>/dev/null | wc -l)
if [ "$PYCACHE_COUNT" -gt 0 ]; then
    echo "Found $PYCACHE_COUNT __pycache__ directories"
    find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned __pycache__ directories${NC}"
else
    echo "No __pycache__ directories found"
fi

# Clean .pyc files
PYC_COUNT=$(find . -name "*.pyc" -type f 2>/dev/null | wc -l)
if [ "$PYC_COUNT" -gt 0 ]; then
    echo "Found $PYC_COUNT .pyc files"
    find . -name "*.pyc" -type f -delete 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned .pyc files${NC}"
else
    echo "No .pyc files found"
fi

# Clean .pyo files
PYO_COUNT=$(find . -name "*.pyo" -type f 2>/dev/null | wc -l)
if [ "$PYO_COUNT" -gt 0 ]; then
    echo "Found $PYO_COUNT .pyo files"
    find . -name "*.pyo" -type f -delete 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned .pyo files${NC}"
fi

# Clean .pytest_cache
if [ -d ".pytest_cache" ]; then
    rm -rf .pytest_cache
    echo -e "${GREEN}✅ Cleaned .pytest_cache${NC}"
fi

# Clean .mypy_cache
if [ -d ".mypy_cache" ]; then
    rm -rf .mypy_cache
    echo -e "${GREEN}✅ Cleaned .mypy_cache${NC}"
fi

# Clean .ruff_cache
if [ -d ".ruff_cache" ]; then
    rm -rf .ruff_cache
    echo -e "${GREEN}✅ Cleaned .ruff_cache${NC}"
fi

# Clean .coverage
if [ -f ".coverage" ]; then
    rm -f .coverage
    echo -e "${GREEN}✅ Cleaned .coverage${NC}"
fi

# Clean htmlcov
if [ -d "htmlcov" ]; then
    rm -rf htmlcov
    echo -e "${GREEN}✅ Cleaned htmlcov${NC}"
fi

# 3. UV cache cleanup
print_section "📦 UV Cache Cleanup"
UV_CACHE_DIR="$HOME/.cache/uv"
if [ -d "$UV_CACHE_DIR" ]; then
    UV_SIZE=$(get_size "$UV_CACHE_DIR")
    echo -e "${YELLOW}UV cache size: $UV_SIZE${NC}"
    read -p "Clean UV cache? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$UV_CACHE_DIR"/*
        echo -e "${GREEN}✅ Cleaned UV cache${NC}"
    else
        echo -e "${YELLOW}Skipped UV cache cleanup${NC}"
    fi
else
    echo "UV cache not found"
fi

# 4. Pip cache cleanup
print_section "📦 Pip Cache Cleanup"
PIP_CACHE_DIR="$HOME/.cache/pip"
if [ -d "$PIP_CACHE_DIR" ]; then
    PIP_SIZE=$(get_size "$PIP_CACHE_DIR")
    echo -e "${YELLOW}Pip cache size: $PIP_SIZE${NC}"
    read -p "Clean pip cache? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pip cache purge 2>/dev/null || rm -rf "$PIP_CACHE_DIR"/*
        echo -e "${GREEN}✅ Cleaned pip cache${NC}"
    else
        echo -e "${YELLOW}Skipped pip cache cleanup${NC}"
    fi
else
    echo "Pip cache not found"
fi

# 5. Hugging Face cache (optional - ask user)
print_section "🤗 Hugging Face Cache Cleanup"
HF_CACHE_DIR="$HOME/.cache/huggingface"
if [ -d "$HF_CACHE_DIR" ]; then
    HF_SIZE=$(get_size "$HF_CACHE_DIR")
    echo -e "${YELLOW}Hugging Face cache size: $HF_SIZE${NC}"
    echo -e "${RED}⚠️  Warning: This contains downloaded models. Cleaning will require re-downloading.${NC}"
    read -p "Clean Hugging Face cache? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$HF_CACHE_DIR"/*
        echo -e "${GREEN}✅ Cleaned Hugging Face cache${NC}"
    else
        echo -e "${YELLOW}Skipped Hugging Face cache cleanup${NC}"
    fi
else
    echo "Hugging Face cache not found"
fi

# 6. Node modules (if exists)
print_section "📦 Node Modules Cleanup"
if [ -d "frontend/node_modules" ]; then
    NODE_SIZE=$(get_size "frontend/node_modules")
    echo -e "${YELLOW}node_modules size: $NODE_SIZE${NC}"
    read -p "Clean node_modules? (will need npm install) [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf frontend/node_modules
        echo -e "${GREEN}✅ Cleaned node_modules${NC}"
    else
        echo -e "${YELLOW}Skipped node_modules cleanup${NC}"
    fi
fi

# 7. Build artifacts
print_section "🔨 Build Artifacts Cleanup"
# Clean dist/
if [ -d "dist" ]; then
    rm -rf dist
    echo -e "${GREEN}✅ Cleaned dist/${NC}"
fi

# Clean build/
if [ -d "build" ]; then
    rm -rf build
    echo -e "${GREEN}✅ Cleaned build/${NC}"
fi

# Clean *.egg-info
EGG_INFO_COUNT=$(find . -name "*.egg-info" -type d 2>/dev/null | wc -l)
if [ "$EGG_INFO_COUNT" -gt 0 ]; then
    find . -name "*.egg-info" -type d -exec rm -rf {} + 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned .egg-info directories${NC}"
fi

# 8. Logs cleanup
print_section "📋 Logs Cleanup"
if [ -d "logs" ]; then
    LOG_SIZE=$(get_size "logs")
    echo -e "${YELLOW}Logs size: $LOG_SIZE${NC}"
    read -p "Clean logs? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        find logs -name "*.log" -type f -delete 2>/dev/null || true
        echo -e "${GREEN}✅ Cleaned log files${NC}"
    else
        echo -e "${YELLOW}Skipped logs cleanup${NC}"
    fi
fi

# 9. Temporary files
print_section "🗑️  Temporary Files Cleanup"
# Clean .tmp files
TMP_COUNT=$(find . -name "*.tmp" -type f 2>/dev/null | wc -l)
if [ "$TMP_COUNT" -gt 0 ]; then
    find . -name "*.tmp" -type f -delete 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned .tmp files${NC}"
fi

# Clean .temp files
TEMP_COUNT=$(find . -name "*.temp" -type f 2>/dev/null | wc -l)
if [ "$TEMP_COUNT" -gt 0 ]; then
    find . -name "*.temp" -type f -delete 2>/dev/null || true
    echo -e "${GREEN}✅ Cleaned .temp files${NC}"
fi

# Final summary
print_section "📊 Disk Usage After Cleanup"
df -h / | tail -1
echo ""

# Docker usage after
echo -e "${BLUE}Docker usage after cleanup:${NC}"
docker system df 2>/dev/null || echo "Docker not running"

echo ""
echo -e "${GREEN}✅ Cleanup completed!${NC}"
echo ""
echo -e "${YELLOW}💡 Tips:${NC}"
echo "  - Run 'make docker-check-space' to check Docker disk usage"
echo "  - Run 'make docker-clean' to clean Docker build cache"
echo "  - Run 'make clean-cache' to clean Python cache files"






