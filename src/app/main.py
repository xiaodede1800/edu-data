"""FastAPI application factory."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.admin import router as admin_router
from app.api.envelope import fail
from app.api.errors import AppError, spec_for
from app.api.health import router as health_router
from app.api.student import router as student_router
from app.config import get_settings
from app.db import init_database, init_engine
from app.observability.context import current_trace_id, reset_trace, start_trace
from app.observability.logging import log_event

settings = get_settings()
logging.basicConfig(level=logging.INFO, format="%(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Development convenience: create the MVP database/schema on first start.
    db_path = settings.db_path()
    need_init = not db_path.exists()
    if not need_init:
        try:
            import sqlite3
            with sqlite3.connect(str(db_path)) as check:
                need_init = check.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='cs_session'"
                ).fetchone() is None
        except sqlite3.Error:
            need_init = True
    if need_init:
        init_database(seed=True)
    init_engine(db_path)
    log_event("info", "service.start", {"env": settings.cs_env})
    yield
    log_event("info", "service.stop", {})
    reset_trace()


def create_app() -> FastAPI:
    app = FastAPI(title="edu-cs-service", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins or ["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def trace_middleware(request: Request, call_next):
        start_trace(request.headers.get("X-Request-Id"))
        try:
            response = await call_next(request)
        except AppError:
            raise
        response.headers["X-Request-Id"] = current_trace_id()
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        log_event("warn", "app.error", {"code": exc.code, "path": request.url.path})
        status = exc.http_status or 500
        return JSONResponse(status_code=status, content=fail(exc.code, exc.message or "请求失败",
                                                             exc.data, current_trace_id()))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        errors = []
        for item in exc.errors():
            errors.append({"loc": item.get("loc"), "msg": item.get("msg"), "type": item.get("type")})
        return JSONResponse(status_code=422, content=fail("CS_VALIDATION_ERROR", "请求参数校验失败",
                                                          {"errors": errors}, current_trace_id()))

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, exc: Exception):
        log_event("error", "app.unhandled", {"path": request.url.path, "error": type(exc).__name__})
        return JSONResponse(status_code=500, content=fail("CS_INTERNAL_ERROR", "系统内部错误",
                                                          None, current_trace_id()))

    app.include_router(health_router)
    app.include_router(student_router)
    app.include_router(admin_router)

    @app.get("/")
    def index():
        return {"service": "edu-cs-service", "docs": "/docs", "health": "/health/live"}

    return app


app = create_app()
