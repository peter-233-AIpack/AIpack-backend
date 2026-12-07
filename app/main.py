import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.api.routers import (
    auth_router,
    callbacks_router,
    docs_router,
    files_router,
    health_router,
    uploads_router,
)
from app.core.config import Settings, get_settings
from app.core.exceptions import (
    AIPackException,
    StatusCode,
    resolve_status_log_level,
    should_include_traceback,
)
from app.core.logging import get_logger, setup_logging
from app.schemas.common import ResponseVo

logger = get_logger(__name__)


def _build_request_log_fields(request: Request, exc: Exception | None = None, **extra_fields: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "request_method": request.method,
        "request_path": request.url.path,
        "path_params": request.path_params,
        "client_host": request.client.host if request.client else None,
        "request_id": getattr(request.state, "request_id", None) or request.headers.get("X-Request-ID"),
        "user_id": getattr(request.state, "user_id", None),
    }
    if exc is not None:
        fields["exception_type"] = type(exc).__name__
    fields.update(extra_fields)
    return jsonable_encoder(fields)


def _log_request_exception(
    request: Request,
    exc: Exception,
    level: int,
    message: str,
    include_traceback: bool = True,
    **extra_fields: Any,
) -> None:
    logger.log(
        level,
        message,
        extra=_build_request_log_fields(request, exc, **extra_fields),
        exc_info=(type(exc), exc, exc.__traceback__) if include_traceback else None,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        setup_logging(log_root=app_settings.log_root)
        logger.info("AIpack backend started (conf=%s, storage=%s, db=%s)",
                    app_settings.aipack_conf_name,
                    app_settings.object_storage.provider,
                    app_settings.database.provider)
        yield

    application = FastAPI(
        title="AIpack API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AIPackException)
    async def aipack_exception_handler(request: Request, exc: AIPackException) -> JSONResponse:
        _log_request_exception(
            request,
            exc,
            level=resolve_status_log_level(exc.status_code),
            message="Handled business exception",
            include_traceback=should_include_traceback(exc.status_code),
            status_code=exc.code,
            error_code=exc.status_code.name,
            error_message=exc.message,
            error_data=exc.data,
        )
        return JSONResponse(status_code=200, content=jsonable_encoder(ResponseVo.from_exception(exc)))

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        _log_request_exception(
            request,
            exc,
            level=logging.WARNING,
            message="Handled request validation error",
            include_traceback=False,
            validation_errors=exc.errors(),
        )
        response_vo = ResponseVo.build(
            status_code=StatusCode.BAD_REQUEST,
            rtype="error",
            message="Request parameter validation failed",
            data=exc.errors(),
        )
        return JSONResponse(status_code=422, content=jsonable_encoder(response_vo))

    @application.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        _log_request_exception(
            request,
            exc,
            level=logging.ERROR,
            message="Handled unexpected server exception",
            include_traceback=True,
            status_code=StatusCode.INTERNAL_ERROR.value.code,
        )
        response_vo = ResponseVo.build(status_code=StatusCode.INTERNAL_ERROR, rtype="none")
        return JSONResponse(status_code=500, content=jsonable_encoder(response_vo))

    application.include_router(health_router, prefix="/api", tags=["health"])
    application.include_router(auth_router, prefix="/api/auth", tags=["auth"])
    application.include_router(uploads_router, prefix="/api/uploads", tags=["uploads"])
    application.include_router(files_router, prefix="/api/files", tags=["files"])
    application.include_router(callbacks_router, prefix="/api/callback", tags=["callback"])
    application.include_router(docs_router, prefix="", tags=["docs"])

    return application


app = create_app()


if __name__ == "__main__":
    current_settings = get_settings()
    run_kwargs: dict[str, Any] = {"host": "0.0.0.0", "port": 8000}
    if current_settings.cert_file_path and current_settings.key_file_path:
        run_kwargs["ssl_certfile"] = current_settings.cert_file_path
        run_kwargs["ssl_keyfile"] = current_settings.key_file_path
    uvicorn.run("app.main:app", **run_kwargs)
