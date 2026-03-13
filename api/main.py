"""
Đây là file để setup server
"""

import os
from contextlib import asynccontextmanager

import fastapi
import httpx
import tritonclient.grpc as grpcclient
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi_sqlalchemy import DBSessionMiddleware
from sqlalchemy import text

from api.controller.route import app_router
from api.handler.exception_handler import http_exception_handler
from api.middleware import AdvancedLoggingMiddleware
from api.middleware.auth_middleware import AuthMiddleware
from module.database.minio_client import MinioClient
from module.database.postgre.database import SessionLocal
from module.database.redis_client import close_redis, initialize_redis, redis_client
from module.utils.log import Logger
from settings import settings


@asynccontextmanager
async def lifespan(_: fastapi.FastAPI):
    """Lifespan context manager cho startup/shutdown events"""
    # Startup
    Logger.info("Starting up application...")

    # Initialize Redis
    await initialize_redis()

    yield

    # Shutdown
    Logger.info("Shutting down application...")
    await close_redis()


app = FastAPI(
    title="AI English API",
    description="API for AI English",
    docs_url=(
        f"{settings.API_PREFIX}/docs" if settings.ENVIRONMENT == "development" else None
    ),
    openapi_url=(
        f"{settings.API_PREFIX}/openapi.json"
        if settings.ENVIRONMENT == "development"
        else None
    ),
    lifespan=lifespan,
)

router = APIRouter(prefix=f"{settings.API_PREFIX}")

app.add_middleware(
    AuthMiddleware,
    exempt_paths={
        f"{settings.API_PREFIX}/",
        f"{settings.API_PREFIX}/auth/login",
        f"{settings.API_PREFIX}/auth/register",
        f"{settings.API_PREFIX}/auth/google/login",  # Google OAuth login endpoint
        f"{settings.API_PREFIX}/docs",
        f"{settings.API_PREFIX}/openapi.json",
        f"{settings.API_PREFIX}/health",
        f"{settings.API_PREFIX}/admin*",
        "/health",
        "/favicon.ico",
    },
)
app.add_middleware(DBSessionMiddleware, db_url=settings.DATABASE_URL)
app.add_middleware(AdvancedLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix=f"{settings.API_PREFIX}", tags=["v1"])


app.include_router(router)
app.include_router(app_router, prefix=f"{settings.API_PREFIX}")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, http_exception_handler)
app.add_exception_handler(Exception, http_exception_handler)


@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint
    Checks: PostgreSQL, Redis, MinIO, Triton
    """

    health_status = {
        "status": "healthy",
        "service": "english-ai-api",
        "dependencies": {},
    }
    all_healthy = True

    # 1. Check PostgreSQL
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        health_status["dependencies"]["postgres"] = {"status": "healthy"}
    except Exception as e:
        health_status["dependencies"]["postgres"] = {
            "status": "unhealthy",
            "error": str(e),
        }
        all_healthy = False

    # 2. Check Redis
    try:
        await redis_client.ping()
        health_status["dependencies"]["redis"] = {"status": "healthy"}
    except Exception as e:
        health_status["dependencies"]["redis"] = {
            "status": "unhealthy",
            "error": str(e),
        }
        all_healthy = False

    # 3. Check MinIO
    try:
        minio = MinioClient.get_instance()
        # Simple check - list buckets
        list(minio.client.list_buckets())
        health_status["dependencies"]["minio"] = {"status": "healthy"}
    except Exception as e:
        health_status["dependencies"]["minio"] = {
            "status": "unhealthy",
            "error": str(e),
        }
        all_healthy = False

    # 4. Check Triton (optional - don't fail if Triton is down)
    try:
        triton_url = settings.TRITON_GRPC_URL
        # If running locally without docker-compose (make api), localhost needs to resolve to actual port
        if "localhost" in triton_url and ":" not in triton_url:
            triton_url = f"{triton_url}:8001"

        triton_client = grpcclient.InferenceServerClient(url=triton_url, verbose=False)
        if triton_client.is_server_live():
            health_status["dependencies"]["triton"] = {"status": "healthy"}
        else:
            health_status["dependencies"]["triton"] = {
                "status": "unhealthy",
                "error": "Server not live",
            }
            # Don't mark all_healthy = False for Triton
    except Exception as e:
        health_status["dependencies"]["triton"] = {
            "status": "degraded",
            "error": str(e),
        }
        # Don't mark all_healthy = False for Triton - it's optional

    # 5. Check Celery Worker
    try:
        from celery import Celery

        celery_app = Celery(broker=settings.REDIS_URL, backend=settings.REDIS_URL)
        # Inspect active workers
        inspect = celery_app.control.inspect(timeout=2.0)
        active_workers = inspect.active()

        if active_workers and len(active_workers) > 0:
            worker_count = len(active_workers)
            health_status["dependencies"]["celery_worker"] = {
                "status": "healthy",
                "workers": worker_count,
            }
        else:
            health_status["dependencies"]["celery_worker"] = {
                "status": "unhealthy",
                "error": "No active workers found",
            }
            all_healthy = False
    except Exception as e:
        health_status["dependencies"]["celery_worker"] = {
            "status": "unhealthy",
            "error": str(e),
        }
        all_healthy = False

    # 6. Check BK LLM (optional - don't fail if LLM is down)
    try:
        llm_url = settings.BK_LLM_BASE_URL
        llm_api_key = settings.BK_API_KEY
        headers = {"Authorization": f"Bearer {llm_api_key}"}

        # Log to debug
        # print(f"Checking LLM at: {llm_url}/models")

        async with httpx.AsyncClient(timeout=5.0) as client:
            # llm_url already contains /v1, so we just append /models
            response = await client.get(f"{llm_url}/models", headers=headers)
            if response.status_code == 200:
                health_status["dependencies"]["bk_llm"] = {"status": "healthy"}
            else:
                health_status["dependencies"]["bk_llm"] = {
                    "status": "unhealthy",
                    "error": f"HTTP {response.status_code}",
                }
    except Exception as e:
        health_status["dependencies"]["bk_llm"] = {
            "status": "degraded",
            "error": str(e),
        }

    # 7. Check Gemini LLM (optional - don't fail if LLM is down)
    try:
        gemini_api_keys = settings.API_KEYS_LIST
        if gemini_api_keys and len(gemini_api_keys) > 0:
            gemini_key = gemini_api_keys[0]  # Use first key to check
            gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}"
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(gemini_url)
                if response.status_code == 200:
                    health_status["dependencies"]["gemini_llm"] = {"status": "healthy"}
                else:
                    health_status["dependencies"]["gemini_llm"] = {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status_code}",
                    }
        else:
            health_status["dependencies"]["gemini_llm"] = {
                "status": "degraded",
                "error": "No API keys configured",
            }
    except Exception as e:
        health_status["dependencies"]["gemini_llm"] = {
            "status": "degraded",
            "error": str(e),
        }

    # Set overall status
    if not all_healthy:
        health_status["status"] = "unhealthy"
        return JSONResponse(status_code=503, content=health_status)

    return health_status


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=3002,
        reload=True,
        reload_dirs=["api", "module"],
        reload_includes=["settings.py", ".env"],
    )
