from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from app.api.deps import DbSessionDep, UploadServiceDep
from app.schemas.common import ResponseVo

router = APIRouter()


@router.post("/storage-event", response_model=ResponseVo[dict[str, int]])
async def storage_event_webhook(
    request: Request,
    session: DbSessionDep,
    upload_service: UploadServiceDep,
) -> ResponseVo[dict[str, int]]:
    raw_body = await request.body()
    processed = await run_in_threadpool(
        upload_service.handle_storage_webhook,
        session,
        headers=request.headers,
        raw_body=raw_body,
    )
    return ResponseVo.silent_success(data={"processed": processed})
