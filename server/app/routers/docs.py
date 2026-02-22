from fastapi import APIRouter, Depends, FastAPI
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi import Request

from server.app.dependencies.auth import get_current_user
from server.app.models.response import AIPackException, StatusCode
from server.app.models.user import User
from utils.helpers.db_storage_helper import Role

docs_router = APIRouter()


@docs_router.get("/openapi.json", include_in_schema=False)
def get_openapi_endpoint(
        req: Request,
        current_user: User = Depends(get_current_user),
):
    if current_user.role != Role.ADMIN.value:
        raise AIPackException(status_code=StatusCode.ACCESS_DENIED)

    app: FastAPI = req.app
    return app.openapi()


@docs_router.get("/docs", include_in_schema=False)
def get_docs(
        current_user: User = Depends(get_current_user)
):
    if current_user.role != Role.ADMIN.value:
        raise AIPackException(status_code=StatusCode.ACCESS_DENIED)

    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="AIpack OpenAPI"
    )


@docs_router.get("/redoc", include_in_schema=False)
def get_redoc(
        current_user: User = Depends(get_current_user)
):
    if current_user.role != Role.ADMIN.value:
        raise AIPackException(status_code=StatusCode.ACCESS_DENIED)

    return get_redoc_html(
        openapi_url="/openapi.json",
        title="AIpack OpenAPI"
    )
