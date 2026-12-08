from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from starlette.responses import HTMLResponse

from app.api.deps import AdminUserDep

router = APIRouter()


@router.get("/openapi.json", include_in_schema=False)
def get_openapi_schema(
    request: Request,
    _: AdminUserDep,
) -> dict[str, Any]:
    app: FastAPI = request.app
    return app.openapi()


@router.get("/docs", include_in_schema=False)
def get_swagger_docs(_: AdminUserDep) -> HTMLResponse:
    return get_swagger_ui_html(openapi_url="/openapi.json", title="AIpack OpenAPI")


@router.get("/redoc", include_in_schema=False)
def get_redoc_docs(_: AdminUserDep) -> HTMLResponse:
    return get_redoc_html(openapi_url="/openapi.json", title="AIpack OpenAPI")
