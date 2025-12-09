#!/bin/bash
# Script để build Docker với BuildKit cache optimization

set -e

# Enable BuildKit
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Building Docker images with BuildKit cache optimization...${NC}"

# Parse arguments
SERVICE="${1:-}"
NO_CACHE="${2:-}"

if [ "$NO_CACHE" == "--no-cache" ]; then
    echo -e "${YELLOW}⚠️  Building without cache${NC}"
    if [ -n "$SERVICE" ]; then
        docker compose build --no-cache --progress=plain "$SERVICE"
    else
        docker compose build --no-cache --progress=plain
    fi
else
    if [ -n "$SERVICE" ]; then
        echo -e "${GREEN}Building service: $SERVICE${NC}"
        docker compose build --progress=plain "$SERVICE"
    else
        echo -e "${GREEN}Building all services...${NC}"
        docker compose build --progress=plain
    fi
fi

echo -e "$  {GREEN}✅ Build completed!${NC}"

# Show cache usage
echo -e "\n${GREEN}📊 Cache usage:${NC}"
docker system df -v | grep -A 5 "Build Cache" || echo "No cache info available"
