import hashlib
import hmac
import json
import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, Body
from typing import List

from ai.agents.interview_analysis_agent.interview_analysis_agent import InterviewAnalysisAgent
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState
from ai.agents.paper_translate_agent.paper_translate_agent import PaperTranslateAgent
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateState
from scripts.cleanup_cos_script import db_helper
from utils.const import MINUTE_SEC, HTTP_METHOD_GET, GB
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from server.app.dependencies.auth import get_current_user
from server.app.models.user import User
from server.app.models.file import FileResponse, ArchiveResponse, ResultResponse, RequestResponse, \
    DownloadInfo, UploadPermission, InterviewAnalysisAgentRequest, PaperTranslateAgentRequest, RequestInfo
from server.app.models.response import ResponseVo, AIPackException, StatusCode
import datetime
from fastapi import BackgroundTasks

from utils.helpers.credential_helper import TencentCredentialHelper
from utils.helpers.db_storage_helper import DBStorageHelper, Bool, UploadStatus
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import parse_filepath, get_uuid, settings

files_router = APIRouter()
agents_router = APIRouter()
requests_router = APIRouter()
downloads_router = APIRouter()
callback_router = APIRouter()


@files_router.get("/upload/permission", response_model=ResponseVo[UploadPermission])
def get_upload_permission(
        filename: str,
        filesize: int,
        is_public: bool,
        current_user: User = Depends(get_current_user)
):
    userid = current_user.user_id

    valid_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._"
    if not all(char in valid_chars for char in filename):
        raise AIPackException(StatusCode.INVALID_FILENAME)

    if filesize > 5 * GB:
        raise AIPackException(StatusCode.FILE_SIZE_EXCEEDED)

    cred_helper = TencentCredentialHelper()
    _, basename, suffix = parse_filepath(filename)

    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    filepath = f"{get_uuid()}{suffix}"
    key = cos_helper.get_key(
        type=CosStorageType.DIRECT if is_public else CosStorageType.PRIVATE,
        userid=userid,
        ainame=None,
        filename=filepath
    )

    resource_location = f"qcs::cos:ap-beijing:uid/1330865413:prefix//1330865413/aipack-direct/{key}" if is_public \
        else f"qcs::cos:ap-beijing:uid/1330865413:prefix//1330865413/aipack-private/{key}"

    policy_dict = {
        "version": "2.0",
        "statement": [
            {
                "effect": "allow",
                "action": [
                    "name/cos:PutObject",
                    "name/cos:InitiateMultipartUpload",
                    "name/cos:CompleteMultipartUpload",
                    "name/cos:AbortMultipartUpload",
                    "name/cos:UploadPart",
                    "name/cos:ListParts",
                    "name/cos:ListMultipartUploads"
                ],
                "resource": [
                    resource_location
                ]
            }
        ],
        "Condition": {
            "numeric_equal": {
                "cos:content-length": [
                    str(filesize)
                ]
            }
        },
    }
    policy_str = json.dumps(policy_dict)
    policy_str = quote(policy_str)
    cred = cred_helper.get_cred(
        params={
            "Name": "aipack-client",
            "Policy": policy_str,
            "DurationSeconds": 10 * MINUTE_SEC,
        }
    )

    bucket = CosStorageType.DIRECT if is_public else CosStorageType.PRIVATE
    permission = UploadPermission(
        cos_bucket=bucket.value,
        key=key,
        expired_at=datetime.datetime.now() + datetime.timedelta(seconds=10 * MINUTE_SEC),
        token=cred.token,
        secret_id=cred.secret_id,
        secret_key=cred.secret_key,
    )
    db_helper.create_upload(
        upload_path=key,
        user_id=userid,
        origin_name=filename,
        is_public=Bool.TRUE.value if is_public else Bool.FALSE.value,
    )
    return ResponseVo.silent_success(data=permission)


@callback_router.post("/cos-status")
def cos_status(body=Body(...)):
    # https://cloud.tencent.com/document/product/583/9707

    secret_key = settings.secrets.backend_callback_secret.encode()
    data = body["data"]
    pred_sig = body["signature"]

    data_bytes = json.dumps(data).encode()
    h = hmac.new(secret_key, data_bytes, hashlib.sha256)
    gt_sig = h.hexdigest()

    events = data["event"]

    if pred_sig != gt_sig:
        raise AIPackException(StatusCode.INVALID_SIGNATURE)

    db_helper = DBStorageHelper()
    local_helper = LocalStorageHelper()
    for record in events["Records"]:
        event_name: str = record["event"]["eventName"]
        if not event_name.startswith("cos:ObjectCreated:"):
            local_helper.log("null", f"event_name: {event_name} not valid.", level=logging.WARNING)
            continue

        bucket_name = record["cos"]["cosBucket"]["name"]
        # complete_key = "/{userid}/{bucket-name}/key/of/file"
        # -> key = "key/of/file"
        complete_key = record["cos"]["cosObject"]["key"]
        complete_key_elems = complete_key.split("/")
        complete_key_elems = [elems.strip() for elems in complete_key_elems if elems.strip()]
        actual_key_elems = complete_key_elems[2:]
        key = "/".join(actual_key_elems)

        if bucket_name == "aipack-private":
            upload = db_helper.get_upload_by_path(key)
            if upload is None or upload.status != UploadStatus.UPLOADING.value:
                local_helper.log("null", f"key: {key}, upload: {upload} not valid.", level=logging.WARNING)
                continue

            _, basename, suffix = parse_filepath(key)
            db_helper.update_upload_status_by_path(
                upload_path=key,
                status=UploadStatus.COMPLETED.value
            )
            db_helper.create_file(
                user_id=upload.user_id,
                file_name=upload.origin_name,
                file_path=f"{basename}{suffix}",
                is_public=Bool.FALSE.value,
            )
        elif bucket_name == "aipack-direct":
            upload = db_helper.get_upload_by_path(key)
            if upload is None or upload.status != UploadStatus.UPLOADING.value:
                local_helper.log("null", f"key: {key}, upload: {upload} not valid.", level=logging.WARNING)
                continue

            _, basename, suffix = parse_filepath(key)
            db_helper.update_upload_status_by_path(
                upload_path=key,
                status=UploadStatus.COMPLETED.value
            )
            db_helper.create_file(
                user_id=upload.user_id,
                file_name=upload.origin_name,
                file_path=f"{basename}{suffix}",
                is_public=Bool.TRUE.value,
            )
        else:
            local_helper.log("null", f"key: {key}, bucket_name: {bucket_name} not valid.", level="WARNING")
            continue


@files_router.delete("/private/{file_id}", response_model=ResponseVo[str])
def delete_private(file_id: int, current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()

    file = db_helper.get_file_by_id(file_id)
    if file is None:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)
    if file.user_id != current_user.user_id or file.is_public == Bool.FALSE.value:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    db_helper.soft_delete_file(file_id)
    return ResponseVo.success(data="File deleted successfully")


@files_router.delete("/public/{file_id}", response_model=ResponseVo[str])
def delete_public(file_id: int, current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()

    file = db_helper.get_file_by_id(file_id)
    if file is None:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)
    if file.user_id != current_user.user_id or file.is_public == Bool.TRUE.value:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    db_helper.soft_delete_file(file_id)
    return ResponseVo.success(data="File deleted successfully")


@files_router.get("/private", response_model=ResponseVo[List[FileResponse]])
def list_private(current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()
    files = db_helper.list_files_by_user(user_id=current_user.user_id, is_public=Bool.FALSE.value)
    return ResponseVo.silent_success(data=files)


@files_router.get("/public", response_model=ResponseVo[List[FileResponse]])
def list_public(current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()
    files = db_helper.list_files_by_user(user_id=current_user.user_id, is_public=Bool.TRUE.value)
    return ResponseVo.silent_success(data=files)


@agents_router.post("/interview-analysis", response_model=ResponseVo[RequestInfo])
def run_interview_analysis(
        request: InterviewAnalysisAgentRequest,
        background_tasks: BackgroundTasks,
        current_user: User = Depends(get_current_user),
):
    record_cos_id = request.record_cos_id

    agent = InterviewAnalysisAgent()
    requestid = get_uuid()
    agent_state = InterviewAnalysisState(
        _global_user_id=current_user.user_id,
        _global_ai_name=agent.name(),
        _global_request_id=requestid,
        record_cos_id=record_cos_id,
        with_sanitized=False,
    )
    config = {
        "configurable": {
            "thread_id": requestid,
            # "checkpoint_id": "1f0d9aab-cacd-6e0a-8007-a0256af8c3bb",
            # "checkpoint_ns": "transcribe_polish_executor:57823f04-4bd1-ce0c-26f6-341b3a915205",
        }
    }

    def start_task(_agent_state: InterviewAnalysisState, _config: dict):
        agent.invoke(_agent_state, _config)

    background_tasks.add_task(start_task, agent_state, config)

    return ResponseVo.success(data=RequestInfo(id=requestid))


@agents_router.post("/paper-translate", response_model=ResponseVo[RequestInfo])
def run_paper_translate(
        request: PaperTranslateAgentRequest,
        background_tasks: BackgroundTasks,
        current_user: User = Depends(get_current_user),
):
    pdf_cos_id = request.pdf_cos_id

    agent = PaperTranslateAgent()
    requestid = get_uuid()
    agent_state = PaperTranslateState(
        _global_user_id=current_user.user_id,
        _global_ai_name=agent.name(),
        _global_request_id=requestid,
        pdf_cos_id=pdf_cos_id,
    )
    config = {
        "configurable": {
            "thread_id": requestid,
            # "checkpoint_id": "1f0d9aab-cacd-6e0a-8007-a0256af8c3bb",
            # "checkpoint_ns": "transcribe_polish_executor:57823f04-4bd1-ce0c-26f6-341b3a915205",
        }
    }

    def start_task(_agent_state: PaperTranslateState, _config: dict):
        agent.invoke(_agent_state, _config)

    background_tasks.add_task(start_task, agent_state, config)

    return ResponseVo.success(data=requestid)


@agents_router.get("/archives", response_model=ResponseVo[List[ArchiveResponse]])
def list_archives(request_id: str, current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()
    archives = db_helper.list_archives_by_request_id(current_user.user_id, request_id)
    return ResponseVo.silent_success(archives)


@agents_router.get("/results", response_model=ResponseVo[List[ResultResponse]])
def list_results(request_id: str, current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()
    results = db_helper.list_results_by_request_id(current_user.user_id, request_id)
    return ResponseVo.silent_success(results)


@requests_router.get("/", response_model=ResponseVo[List[RequestResponse]])
def list_requests(current_user: User = Depends(get_current_user)):
    db_helper = DBStorageHelper()
    requests = db_helper.list_requests_by_user(current_user.user_id)
    return ResponseVo.silent_success(requests)


@downloads_router.get("/archives/{archive_id}", response_model=ResponseVo[DownloadInfo])
def download_archive_info(archive_id: str, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DBStorageHelper()
    archive = db_helper.get_archive_by_id(archive_id)

    if not archive:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if archive.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    download_url = cos_helper.get_presigned_url(
        type=CosStorageType.ARCHIVE,
        userid=archive.user_id,
        ainame=archive.ai_name,
        filename=archive.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/results/{result_id}", response_model=ResponseVo[DownloadInfo])
def download_result_info(result_id: str, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DBStorageHelper()
    result = db_helper.get_result_by_id(result_id)

    if not result:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if result.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    download_url = cos_helper.get_presigned_url(
        type=CosStorageType.RESULT,
        userid=result.user_id,
        ainame=result.ai_name,
        filename=result.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/private/{file_id}", response_model=ResponseVo[DownloadInfo])
def download_private_info(file_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DBStorageHelper()
    file = db_helper.get_file_by_id(file_id)

    if not file or file.is_public != Bool.FALSE.value:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if file.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    download_url = cos_helper.get_presigned_url(
        type=CosStorageType.PRIVATE,
        userid=file.user_id,
        ainame=None,
        filename=file.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/public/{file_id}", response_model=ResponseVo[DownloadInfo])
def download_public_info(file_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DBStorageHelper()
    file = db_helper.get_file_by_id(file_id)

    if not file or file.is_public != Bool.TRUE.value:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if file.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    download_url = cos_helper.get_presigned_url(
        type=CosStorageType.PUBLIC,
        userid=file.user_id,
        ainame=None,
        filename=file.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))
