from app.api.routers.auth import router as auth_router
from app.api.routers.callbacks import router as callbacks_router
from app.api.routers.docs import router as docs_router
from app.api.routers.files import router as files_router
from app.api.routers.health import router as health_router
from app.api.routers.uploads import router as uploads_router

__all__ = [
    "auth_router",
    "callbacks_router",
    "docs_router",
    "files_router",
    "health_router",
    "uploads_router",
]
