import json

import uvicorn
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from starlette.responses import JSONResponse

from server.app.models.response import StatusCode, ResponseVo, AIPackException
from server.app.routers.docs import docs_router

from utils.log.setup import setup_tracer, setup_logger
from utils.misc.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="AIPack API",
    lifespan=lifespan,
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

# Error handling
from fastapi import Request, HTTPException


@app.exception_handler(AIPackException)
async def ai_pack_exception_handler(request: Request, exc: AIPackException):
    response_vo = ResponseVo.build(
        status_code=exc.status_code,
        rtype="none",
        data=exc.status_code.value.message
    )
    return JSONResponse(
        status_code=exc.status_code.value.code,
        content=jsonable_encoder(response_vo)
    )


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    response_vo = ResponseVo.build(
        status_code=StatusCode.BAD_REQUEST,
        rtype="none",
        message="request input structure not valid",
        data=exc.errors()
    )
    return JSONResponse(
        status_code=StatusCode.BAD_REQUEST.value.code,
        content=jsonable_encoder(response_vo)
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    response_vo = ResponseVo.silent_failed(
        data=exc.detail
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(response_vo)
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    response_vo = ResponseVo.build(
        status_code=StatusCode.INTERNAL_ERROR,
        rtype="none",
        data=str(exc)
    )
    return JSONResponse(
        status_code=StatusCode.INTERNAL_ERROR.value.code,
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
    return {"message": settings.welcome_message}


if __name__ == "__main__":
    setup_tracer()
    setup_logger()

    with open("openapi.json", "w") as fp:
        api_dict = app.openapi()
        json.dump(api_dict, fp)
    uvicorn.run(
        app, host="0.0.0.0", port=8000,
        ssl_certfile=settings.cert_file_path,
        ssl_keyfile=settings.key_file_path,
    )
