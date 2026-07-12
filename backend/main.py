# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.config import settings
from app.database import init_db, close_db

logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG" if settings.DEBUG else "INFO",
    colorize=True,
)
logger.add("logs/recoverbd.log", rotation="10 MB", retention="30 days", level="INFO")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION} [{settings.APP_ENV}]")
    await init_db()
    yield
    logger.info("Shutting down...")
    await close_db()


# Security scheme for Swagger UI
security_scheme = HTTPBearer()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Lost & Found Intelligence Platform for Bangladesh",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

# Add Bearer token security to OpenAPI schema
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-Powered Lost & Found Intelligence Platform for Bangladesh",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.DEBUG else ["recoverbd.com", "*.recoverbd.com"],
)

# ─── Routers ───────────────────────────────────────────────────────────────────
from app.routers.auth import router as auth_router
from app.routers.lost_items import router as lost_items_router
from app.routers.found_items import router as found_items_router
from app.routers.matches import router as matches_router
from app.routers.claims import router as claims_router
from app.routers.notifications import router as notifications_router
from app.routers.admin import router as admin_router
from app.routers.analytics import router as analytics_router
from app.routers.images import router as images_router
from app.routers.search import router as search_router

app.include_router(auth_router,          prefix="/api/v1/auth",          tags=["Authentication"])
app.include_router(lost_items_router,    prefix="/api/v1/lost-items",     tags=["Lost Items"])
app.include_router(found_items_router,   prefix="/api/v1/found-items",    tags=["Found Items"])
app.include_router(matches_router,       prefix="/api/v1/matches",        tags=["Matches"])
app.include_router(claims_router,        prefix="/api/v1/claims",         tags=["Claims"])
app.include_router(notifications_router, prefix="/api/v1/notifications",  tags=["Notifications"])
app.include_router(admin_router,         prefix="/api/v1/admin",          tags=["Admin"])
app.include_router(analytics_router,     prefix="/api/v1/analytics",      tags=["Analytics"])
app.include_router(images_router,        prefix="/api/v1/images",         tags=["Images"])
app.include_router(search_router,        prefix="/api/v1/search",         tags=["AI Search"])


@app.get("/api/health", tags=["Health"])
async def health_check():
    return JSONResponse(content={
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    })


@app.get("/", include_in_schema=False)
async def root():
    return JSONResponse(content={"message": f"Welcome to {settings.APP_NAME} API"})
