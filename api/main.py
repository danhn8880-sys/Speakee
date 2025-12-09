"""
Đây là file để setup server
"""

from contextlib import asynccontextmanager

import fastapi

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi_sqlalchemy import DBSessionMiddleware

from api.controller.route import app_router
from api.handler.exception_handler import http_exception_handler
from api.middleware import AdvancedLoggingMiddleware
from api.middleware.auth_middleware import AuthMiddleware
from module.utils.log import setup_logger
from module.database.redis_client import initialize_redis, close_redis
from settings import settings

logger = setup_logger(__name__)


@asynccontextmanager
async def lifespan(_: fastapi.FastAPI):
    """Lifespan context manager cho startup/shutdown events"""
    # Startup
    logger.info("Starting up application...")

    # Initialize Redis
    await initialize_redis()

    yield

    # Shutdown
    logger.info("Shutting down application...")
    await close_redis()


app = FastAPI(
    title="AI English API",
    description="API for AI English",
    docs_url=f"{settings.API_PREFIX}/swagger" if settings.DEV else None,
    openapi_url=f"{settings.API_PREFIX}/openapi.json" if settings.DEV else None,
    lifespan=lifespan,
)

router = APIRouter(prefix=f"{settings.API_PREFIX}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    AuthMiddleware,
    exempt_paths={
        f"{settings.API_PREFIX}/",
        f"{settings.API_PREFIX}/auth/login",
        f"{settings.API_PREFIX}/auth/register",
        f"{settings.API_PREFIX}/swagger",
        f"{settings.API_PREFIX}/openapi.json",
        f"{settings.API_PREFIX}/health",
    },
)
app.add_middleware(DBSessionMiddleware, db_url=settings.DATABASE_URL)
app.add_middleware(AdvancedLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix=f"{settings.API_PREFIX}", tags=["be-v1"])


@router.get("/")
def root():
    """Root endpoint"""
    return {"message": "Hello, FastAPI!"}


app.include_router(router)
app.include_router(app_router, prefix=f"{settings.API_PREFIX}")

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, http_exception_handler)
app.add_exception_handler(Exception, http_exception_handler)


@app.get("/health")
async def health_check():
    """Health check endpoint for Docker"""
    return {"status": "healthy", "service": "english-ai-api"}
