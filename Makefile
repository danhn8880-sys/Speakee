.PHONY: help run frontend check ruff database lint api start-all stop-all status clean-cache cleanup
.PHONY: docker-build docker-build-api docker-build-frontend docker-build-all
.PHONY: docker-up docker-down docker-restart docker-logs docker-ps
.PHONY: docker-buildx-prepare docker-buildx-clean docker-buildx-reset
.PHONY: docker-clean docker-clean-all docker-check-space docker-prune
.PHONY: migration-create migration-upgrade migration-downgrade migration-history migration-current migration-revision migration-stamp
.PHONY: worker stop-tts start-dev-tts start-pro-tts docker-build-dev docker-build-prod

# Use bash for better compatibility
SHELL := /bin/bash

# Colors removed for cleaner output

# Enable BuildKit by default
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

# === Help ===
help:
	@echo "English AI - Makefile Commands"
	@echo ""
	@echo "Development:"
	@echo "  make api              - Run API locally with uv"
	@echo "  make frontend        - Run frontend locally"
	@echo "  make database        - Start PostgreSQL database"
	@echo "  make start-all       - Start all services (database + API + frontend)"
	@echo "  make stop-all        - Stop all services"
	@echo "  make status          - Check status of all services"
	@echo ""`
	@echo "Code Quality:"
	@echo "  make lint            - Run mypy type checking"
	@echo "  make ruff            - Run ruff linter and auto-fix"
	@echo "  make check           - Run both lint and ruff"
	@echo ""
	@echo "Docker Build:"
	@echo "  make docker-build-api        - Build API image with BuildKit cache"
	@echo "  make docker-build-frontend   - Build frontend image"
	@echo "  make docker-build-all        - Build all images"
	@echo "  make docker-build           - Alias for docker-build-all"
	@echo ""
	@echo "Docker Compose:"
	@echo "  make docker-up       - Start all services with Docker Compose"
	@echo "  make docker-down     - Stop all services"
	@echo "  make docker-restart  - Restart all services"
	@echo "  make docker-logs     - Show logs from all services"
	@echo "  make docker-ps       - Show running containers"
	@echo ""
	@echo "Database Migration:"
	@echo "  make migration-create      - Create new migration file (use: make migration-create MSG='message')"
	@echo "  make migration-revision    - Auto-generate migration from models"
	@echo "  make migration-upgrade     - Apply all pending migrations (upgrade to head)"
	@echo "  make migration-downgrade   - Rollback one migration (use: make migration-downgrade REV='-1')"
	@echo "  make migration-history     - Show migration history"
	@echo "  make migration-current     - Show current database revision"
	@echo "  make migration-stamp       - Stamp database to specific revision"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean-cache        - Clean Python cache files"
	@echo "  make cleanup            - Full cleanup (interactive)"
	@echo "  make docker-clean      - Clean Docker build cache"
	@echo "  make docker-clean-all  - Clean all Docker resources"
	@echo "  make docker-check-space - Check Docker disk usage"
	@echo "  make docker-prune      - Prune Docker system"

# === Development ===
worker:
	@echo "Starting worker locally..."
	uv run celery -A module.worker.tasks worker --loglevel=info

api:
	@echo "Starting API locally..."
	uv run -m api.main

frontend:
	@echo "Starting frontend locally..."
	cd frontend && npm run dev

database:
	@echo "Starting PostgreSQL database..."
	docker compose up -d postgres
	@echo "Database started!"
	@echo "   Connection: postgresql://\$${POSTGRES_USER}:\$${POSTGRES_PASSWORD}@localhost:\$${POSTGRES_PORT:-5432}/\$${POSTGRES_DB}"

# === Service Management ===
start-all:
	@echo "Starting English AI (Database + API + Frontend)..."
	@echo "Starting PostgreSQL..."
	@docker compose up -d postgres
	@sleep 3
	@echo "Starting API backend..."
	@uv run uvicorn api.main:app --host 0.0.0.0 --port 3002 --reload --reload-dir api --reload-dir module --reload-dir settings.py --workers 5 &
	@sleep 3
	@echo "Starting frontend..."
	@echo "All services started!"
	@echo "Frontend: http://localhost:3030"
	@echo "API: http://localhost:5055"
	@echo "API Docs: http://localhost:5055/docs"
	@cd frontend && npm run dev

stop-all:
	@echo "Stopping all English AI services..."
	@pkill -f "next dev" || true
	@pkill -f "uvicorn api.main:app" || true
	@docker compose down
	@echo "All services stopped!"

# === Code Quality ===
lint:
	@echo "Running mypy type checking..."
	uv run python -m mypy .

ruff:
	@echo "Running ruff linter..."
	uv run ruff check . --fix

check: lint ruff
	@echo "Code quality checks completed!"

# === Database Migration ===
# Tạo file migration mới (không tự động generate) 
# VD: make migration-create MSG='add_user_table'
migration-create:
	@if [ -z "$(MSG)" ]; then \
		echo "Error: MSG parameter is required"; \
		echo "Usage: make migration-create MSG='your migration message'"; \
		exit 1; \
	fi
	@echo "Creating new migration: $(MSG)"
	uv run alembic revision -m "$(MSG)"
	@echo "Migration created!"

# Tự động tạo migration từ models (autogenerate)
# Ví dụ: make migration-revision MSG='update_user_model'
migration-revision:
	@echo "Auto-generating migration from models..."
	@echo "Checking database status..."
	@if ! uv run alembic current 2>&1 | grep -q "Rev:"; then \
		echo "Database not initialized. Attempting to upgrade to head..."; \
		if ! uv run alembic upgrade head 2>/dev/null; then \
			echo "Upgrade failed. Stamping database with head revision..."; \
			uv run alembic stamp head 2>/dev/null || echo "Warning: Could not stamp database"; \
		fi \
	else \
		echo "Database is initialized. Ensuring it's up to date..."; \
		uv run alembic upgrade head 2>/dev/null || true; \
	fi
	@if [ -z "$(MSG)" ]; then \
		uv run alembic revision --autogenerate || (echo "Error: Failed to generate migration. Database may not be up to date. Try running 'make migration-upgrade' first." && exit 1); \
	else \
		uv run alembic revision --autogenerate -m "$(MSG)" || (echo "Error: Failed to generate migration. Database may not be up to date. Try running 'make migration-upgrade' first." && exit 1); \
	fi
	@echo "Migration generated!"
	@echo "Please review the generated migration before applying!"

# Áp dụng tất cả migrations chưa chạy (upgrade to head)
# Ví dụ: make migration-revision MSG='update_user_model'
migration-up:
	@echo "Upgrading database to latest migration..."
	@if [ -z "$(REV)" ]; then \
		uv run alembic upgrade head; \
	else \
		uv run alembic upgrade $(REV); \
	fi
	@echo "Database upgraded!"

# Rollback migration (cần xác nhận)
# Ví dụ: make migration-downgrade REV='-1' (rollback 1 bước)
migration-downgrade:
	@if [ -z "$(REV)" ]; then \
		echo "Error: REV parameter is required"; \
		echo "Usage: make migration-downgrade REV='-1' (or specific revision)"; \
		exit 1; \
	fi
	@echo "Warning: Downgrading database to revision: $(REV)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		uv run alembic downgrade $(REV); \
		echo "Database downgraded!"; \
	else \
		echo "Cancelled."; \
	fi

# Hiển thị lịch sử migrations
migration-history:
	@echo "Migration history:"
	uv run alembic history --verbose

migration-current:
	@echo "Current database revision:"
	uv run alembic current

#  make migration-stamp REV='revision_id'
migration-stamp:
	@if [ -z "$(REV)" ]; then \
		echo "Error: REV parameter is required"; \
		echo "Usage: make migration-stamp REV='revision_id'"; \
		exit 1; \
	fi
	@echo "Stamping database to revision: $(REV)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		uv run alembic stamp $(REV); \
		echo "Database stamped!"; \
	else \
		echo "Cancelled."; \
	fi

# === Docker Build ===
docker-build-api:
	@echo "Building API image..."
	docker compose build --progress=plain api

docker-build-frontend:
	@echo "Building frontend image..."
	docker compose build --progress=plain frontend

docker-build-all:
	@echo "Building all images..."
	docker compose --profile all build --parallel
	@echo "All images built!"

docker-build: docker-build-all

# === Docker Compose - Multi-file Setup ===
# Base: docker-compose.yml (shared: postgres, minio, triton)
# Dev:  docker-compose.dev.yml
# Prod: docker-compose.prod.yml

# Shared infrastructure only (postgres, minio, triton)
up-shared:
	@echo "Starting shared infrastructure services..."
	docker compose -f docker-compose.yml up -d
	@echo "Shared services started!"
	@echo "  PostgreSQL: localhost:${POSTGRES_PORT:-5432}"
	@echo "  MinIO Console: http://localhost:${MINIO_CONSOLE_PORT:-9011}"
	@echo "  Triton HTTP: http://localhost:${TRITON_HTTP_PORT:-8003}"

# Development environment (shared + dev services)
up-dev:
	@echo "Starting DEV environment..."
	docker compose -f docker-compose.yml up -d
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build frontend-dev api-dev worker-dev
	@echo "DEV environment started!"
	@echo "  Frontend: http://localhost:${WEB_DEV_PORT:-3031}"
	@echo "  API: http://localhost:${API_DEV_PORT:-5056}"
	@echo "  API Docs: http://localhost:${API_DEV_PORT:-5056}/docs"

# Production environment (shared + prod services)
up-prod:
	@echo "Starting PROD environment..."
	docker compose -f docker-compose.yml up -d
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
	@echo "PROD environment started!"
	@echo "  Frontend: http://localhost:${WEB_PORT:-3030}"
	@echo "  API: http://localhost:${API_PORT:-5055}"
	@echo "  API Docs: http://localhost:${API_PORT:-5055}/docs"

# All environments (shared + dev + prod)
up-all:
	@echo "Starting ALL environments (DEV + PROD)..."
	docker compose -f docker-compose.yml up -d
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml up -d
	@echo "All environments started!"
	@echo "  DEV Frontend: http://localhost:${WEB_DEV_PORT:-3031}"
	@echo "  DEV API: http://localhost:${API_DEV_PORT:-5056}"
	@echo "  PROD Frontend: http://localhost:${WEB_PORT:-3030}"
	@echo "  PROD API: http://localhost:${API_PORT:-5055}"

# Stop services
down-shared:
	@echo "Stopping shared services..."
	docker compose -f docker-compose.yml down
	@echo "Shared services stopped!"

down-dev:
	@echo "Stopping DEV services..."
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down --remove-orphans
	@echo "DEV services stopped!"

down-prod:
	@echo "Stopping PROD services..."
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down --remove-orphans
	@echo "PROD services stopped!"

down-all:
	@echo "Stopping ALL services..."
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml down --remove-orphans
	@echo "All services stopped!"

# Restart services
restart-dev: down-dev up-dev
restart-prod: down-prod up-prod
restart-all: down-all up-all

# Logs
logs-shared:
	docker compose -f docker-compose.yml logs -f

logs-dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f

logs-prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f

logs-all:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml logs -f

# Status
ps-shared:
	docker compose -f docker-compose.yml ps

ps-dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml ps

ps-prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml ps

ps-all:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml ps

# Build
build-dev:
	@echo "Building DEV images..."
	docker compose -f docker-compose.yml -f docker-compose.dev.yml build --parallel
	@echo "DEV images built!"

build-prod:
	@echo "Building PROD images..."
	docker compose -f docker-compose.yml -f docker-compose.prod.yml build --parallel
	@echo "PROD images built!"

build-all:
	@echo "Building ALL images..."
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml build --parallel
	@echo "All images built!"

# Aliases for backward compatibility
docker-dev: up-dev
docker-prod: up-prod
docker-infra: up-shared
docker-all: up-all
docker-up: up-prod
docker-down: down-all
docker-down-dev: down-dev
docker-restart: restart-prod
docker-logs: logs-all
docker-logs-dev: logs-dev
docker-ps:
	@echo "Docker containers status:"
	docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.prod.yml ps

# === Docker Buildx (Multi-platform) ===
docker-buildx-prepare:
	@echo "Preparing multi-platform builder..."
	@docker buildx inspect multi-platform-builder >/dev/null 2>&1 || \
		docker buildx create --use --name multi-platform-builder --driver docker-container
	@docker buildx use multi-platform-builder
	@echo "Buildx builder ready!"

docker-buildx-clean:
	@echo "Cleaning up buildx builders..."
	@docker buildx rm multi-platform-builder 2>/dev/null || true
	@docker ps -a | grep buildx_buildkit | awk '{print $$1}' | xargs -r docker rm -f 2>/dev/null || true
	@echo "Buildx cleanup complete!"

docker-buildx-reset: docker-buildx-clean docker-buildx-prepare
	@echo "Buildx builder reset!"

# === Cleanup ===
clean-cache:
	@echo "Cleaning cache directories..."
	@find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name ".mypy_cache" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name ".ruff_cache" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name ".pytest_cache" -type d -exec rm -rf {} + 2>/dev/null || true
	@find . -name "*.pyc" -type f -delete 2>/dev/null || true
	@find . -name "*.pyo" -type f -delete 2>/dev/null || true
	@find . -name "*.pyd" -type f -delete 2>/dev/null || true
	@echo "Cache directories cleaned!"

cleanup:
	@echo "Starting comprehensive cleanup..."
	@bash scripts/cleanup.sh

docker-clean:
	@echo "Cleaning Docker build cache..."
	docker builder prune -f
	@echo "Docker build cache cleaned!"

docker-clean-all:
	@echo "Cleaning all Docker resources (images, containers, volumes, networks)..."
	@echo "Warning: This will remove:"
	@echo "  - All stopped containers"
	@echo "  - All unused networks"
	@echo "  - All dangling images"
	@echo "  - All build cache"
	@read -p "Continue? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker system prune -a --volumes -f; \
		echo "All Docker resources cleaned!"; \
		docker system df; \
	else \
		echo "Cancelled."; \
	fi

docker-check-space:
	@echo "Docker disk usage:"
	@docker system df
	@echo ""
	@echo "To free up space:"
	@echo "  make docker-clean       - Clean build cache only"
	@echo "  make docker-clean-all   - Clean everything (containers, images, volumes)"
	@echo "  make docker-prune       - Prune unused Docker resources"

docker-prune:
	@echo "Warning: Pruning Docker system (removes unused images, containers, networks)..."
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker system prune -a -f; \
		echo "Docker system pruned!"; \
	else \
		echo "Cancelled."; \
	fi

# === AI Services ===
ai-logs:
	docker compose logs -f triton-server

ai-restart:
	docker compose restart triton-server

# Default target
.DEFAULT_GOAL := help
