from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUserDep, DbSessionDep, FileServiceDep
from app.core.enums import FileVisibility
from app.schemas.common import PageData, ResponseVo
from app.schemas.file import DownloadUrlResponse, FileItemResponse

router = APIRouter()


@router.get("", response_model=ResponseVo[PageData[FileItemResponse]])
def list_files(
    current_user: CurrentUserDep,
    session: DbSessionDep,
    file_service: FileServiceDep,
    visibility: Annotated[FileVisibility, Query()] = FileVisibility.PRIVATE,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    keyword: Annotated[str | None, Query(max_length=100)] = None,
) -> ResponseVo[PageData[FileItemResponse]]:
    result = file_service.list_files(
        session,
        user_id=current_user.user_id,
        visibility=visibility,
        offset=offset,
        limit=limit,
        keyword=keyword,
    )
    return ResponseVo.silent_success(
        data=PageData[FileItemResponse](
            items=[FileItemResponse.model_validate(item) for item in result.items],
            total=result.total,
            offset=result.offset,
            limit=result.limit,
        )
    )


@router.get("/{file_id}/download", response_model=ResponseVo[DownloadUrlResponse])
def get_download_url(
    file_id: int,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    file_service: FileServiceDep,
) -> ResponseVo[DownloadUrlResponse]:
    result = file_service.get_download_url(
        session,
        user_id=current_user.user_id,
        role=current_user.role,
        file_id=file_id,
    )
    return ResponseVo.success(
        data=DownloadUrlResponse(
            download_url=result.download_url,
            file_name=result.file_name,
            expires_in=result.expires_in,
        )
    )


@router.delete("/{file_id}", response_model=ResponseVo[None])
def delete_file(
    file_id: int,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    file_service: FileServiceDep,
) -> ResponseVo[None]:
    file_service.soft_delete_file(
        session,
        user_id=current_user.user_id,
        role=current_user.role,
        file_id=file_id,
    )
    return ResponseVo.success(data=None, message="File deleted successfully")
