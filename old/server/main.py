import json
import logging
from typing import Any

import uvicorn
from fastapi import FastAPI, Request, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from starlette.responses import JSONResponse

from server.app.models.response import ResponseVo
from server.app.routers.docs import docs_router
from utils.log.setup import LogHelper
from utils.misc.exceptions import (
    AIPackException,
    StatusCode,
    resolve_status_log_level,
    should_include_traceback,
)
from utils.misc.settings import settings

logger = LogHelper.get_logger(__name__)


def _build_request_log_fields(request: Request, exc: Exception | None = None, **extra_fields: Any) -> dict[str, Any]:
    fields = {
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


def _handled_json_response(response_vo: ResponseVo[Any]) -> JSONResponse:
    return JSONResponse(status_code=200, content=jsonable_encoder(response_vo))


app = FastAPI(
    title="AIPack API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Adjust for frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(AIPackException)
async def ai_pack_exception_handler(request: Request, exc: AIPackException):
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
    return _handled_json_response(ResponseVo.from_exception(exc))

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    _log_request_exception(
        request,
        exc,
        level=logging.ERROR,
        message="Handled unexpected server exception",
        include_traceback=True,
        status_code=StatusCode.INTERNAL_ERROR.value.code,
    )
    response_vo = ResponseVo.build(status_code=StatusCode.INTERNAL_ERROR, rtype="none")
    return JSONResponse(
        status_code=500,
        content=jsonable_encoder(response_vo)
    )


# Include routers
from server.app.routers.auth import router as auth_router
from server.app.routers.files import files_router, agents_router, requests_router, downloads_router, callback_router

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(files_router, prefix="/api/files", tags=["files"])
app.include_router(agents_router, prefix="/api/agents", tags=["agents"])
app.include_router(requests_router, prefix="/api/requests", tags=["requests"])
app.include_router(downloads_router, prefix="/api/downloads", tags=["downloads"])
app.include_router(callback_router, prefix="/api/callback", tags=["callback"])
app.include_router(docs_router, prefix="", tags=["docs"])


@app.get("/api")
def root():
    return {"message": settings.app.welcome_message}


if __name__ == "__main__":
    with open("openapi.json", "w") as fp:
        api_dict = app.openapi()
        json.dump(api_dict, fp)
    uvicorn.run(
        app, host="0.0.0.0", port=8000,
        ssl_certfile=settings.server.tls.cert_file_path,
        ssl_keyfile=settings.server.tls.key_file_path,
    )
