from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSessionDep, UploadServiceDep
from app.schemas.common import ResponseVo
from app.schemas.file import FileItemResponse
from app.schemas.upload import (
    CompleteMultipartRequest,
    MultipartInitRequest,
    MultipartInitResponse,
    PartUploadUrlItem,
    SignMultipartPartsRequest,
    SignMultipartPartsResponse,
    SinglePresignRequest,
    SinglePresignResponse,
)

router = APIRouter()


@router.post("/presign", response_model=ResponseVo[SinglePresignResponse])
def create_single_upload_presign(
    payload: SinglePresignRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    upload_service: UploadServiceDep,
) -> ResponseVo[SinglePresignResponse]:
    result = upload_service.create_single_upload(
        session,
        user_id=current_user.user_id,
        filename=payload.filename,
        filesize=payload.filesize,
        visibility=payload.visibility,
        content_type=payload.content_type,
    )
    return ResponseVo.silent_success(
        data=SinglePresignResponse(
            upload_id=result.upload_id,
            object_key=result.object_key,
            upload_url=result.upload_url,
            expires_at=result.expires_at,
        )
    )


@router.post("/multipart/init", response_model=ResponseVo[MultipartInitResponse])
def init_multipart_upload(
    payload: MultipartInitRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    upload_service: UploadServiceDep,
) -> ResponseVo[MultipartInitResponse]:
    result = upload_service.init_multipart_upload(
        session,
        user_id=current_user.user_id,
        filename=payload.filename,
        filesize=payload.filesize,
        visibility=payload.visibility,
        content_type=payload.content_type,
    )
    return ResponseVo.silent_success(
        data=MultipartInitResponse(
            upload_id=result.upload_id,
            object_key=result.object_key,
            chunk_size=result.chunk_size,
            total_parts=result.total_parts,
            parts=[
                PartUploadUrlItem(
                    part_number=p.part_number,
                    content_length=p.content_length,
                    upload_url=p.upload_url,
                )
                for p in result.parts
            ],
            expires_at=result.expires_at,
        )
    )


@router.post("/multipart/{upload_id}/sign-parts", response_model=ResponseVo[SignMultipartPartsResponse])
def sign_multipart_parts(
    upload_id: int,
    payload: SignMultipartPartsRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    upload_service: UploadServiceDep,
) -> ResponseVo[SignMultipartPartsResponse]:
    parts = upload_service.sign_multipart_parts(
        session,
        user_id=current_user.user_id,
        upload_id=upload_id,
        part_numbers=payload.part_numbers,
    )
    return ResponseVo.silent_success(
        data=SignMultipartPartsResponse(
            upload_id=upload_id,
            parts=[
                PartUploadUrlItem(
                    part_number=p.part_number,
                    content_length=p.content_length,
                    upload_url=p.upload_url,
                )
                for p in parts
            ],
        )
    )


@router.post("/multipart/{upload_id}/complete", response_model=ResponseVo[FileItemResponse])
def complete_multipart_upload(
    upload_id: int,
    payload: CompleteMultipartRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
    upload_service: UploadServiceDep,
) -> ResponseVo[FileItemResponse]:
    file_obj = upload_service.complete_multipart_upload(
        session,
        user_id=current_user.user_id,
        upload_id=upload_id,
        parts=payload.parts,
    )
    return ResponseVo.success(
        data=FileItemResponse.model_validate(file_obj),
        message="Upload completed successfully",
    )
