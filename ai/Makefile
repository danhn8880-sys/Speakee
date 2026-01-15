.PHONY: help build-dev build-prod run-dev run-prod logs clean

SHELL := /bin/bash
export DOCKER_BUILDKIT=1

IMAGE_NAME ?= speakee-triton
ENV_FILE ?= .env
GPU ?= all

help:
	@echo "AI (Triton) Make targets"
	@echo "  make build-dev   - Build image for development tag"
	@echo "  make build-prod  - Build image for production tag"
	@echo "  make run-dev     - Run dev image with local mounts (foreground)"
	@echo "  make run-prod    - Run prod image detached (restart unless-stopped)"
	@echo "  make logs        - Tail Triton logs (container must be running)"
	@echo "  make clean       - Remove dangling images"

build-dev:
	docker build -f Dockerfile -t $(IMAGE_NAME):dev .

build-prod:
	docker build -f Dockerfile -t $(IMAGE_NAME):prod .

run-dev:
	docker run --rm --gpus $(GPU) \
		-p 8001:8001 -p 8002:8002 \
		--env-file $(ENV_FILE) \
		-v $(PWD)/model_repository:/models \
		-v $$HOME/.cache/huggingface:/app/.cache/huggingface \
		$(IMAGE_NAME):dev

run-prod:
	docker run -d --name triton-server \
		--restart unless-stopped \
		--gpus $(GPU) \
		-p 8001:8001 -p 8002:8002 \
		--env-file $(ENV_FILE) \
		-v $(PWD)/model_repository:/models \
		-v $$HOME/.cache/huggingface:/app/.cache/huggingface \
		$(IMAGE_NAME):prod

logs:
	docker logs -f triton-server

clean:
	docker image prune -f

