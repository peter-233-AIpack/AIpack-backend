import hashlib
import hmac
import json
import logging
from urllib.parse import quote

from fastapi import APIRouter, Depends, Body
from typing import List

from langchain_core.runnables import RunnableConfig

from ai.agents.base_agent import BaseContext, RunnableConfigConfigurable
from ai.agents.interview_analysis_agent.const import INTERVIEW_ANALYSIS_STATE_VERSION
from ai.agents.interview_analysis_agent.interview_analysis_agent import InterviewAnalysisAgent
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisInputState
from ai.agents.paper_translate_agent.const import PAPER_TRANSLATE_STATE_VERSION
from ai.agents.paper_translate_agent.paper_translate_agent import PaperTranslateAgent
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateInputState
from server.app.dependencies.auth import get_current_user
from server.app.models.user import User
from server.app.models.file import FileResponse, ArchiveResponse, ResultResponse, RequestResponse, \
    DownloadInfo, UploadPermission, InterviewAnalysisAgentRequest, PaperTranslateAgentRequest, RequestInfo
from server.app.models.response import ResponseVo
import datetime
from fastapi import BackgroundTasks

from server.const import CREDENTIAL_HELPER_TYPE, COS_STORAGE_HELPER_TYPE, DB_STORAGE_HELPER_TYPE, \
    LOCAL_STORAGE_HELPER_TYPE
from utils.cos_storage.base_cos_storage_helper import CosStorageType
from utils.cos_storage.cos_storage_helper_provider import CosStorageHelperProvider
from utils.credential.credential_helper_provider import CredentialHelperProvider
from utils.db_storage.base_db_storage_helper import Bool, UploadStatus
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.log.setup import LogHelper
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.const import GB, EMPTY_STR, MINUTE_SEC, HTTP_METHOD_GET
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.msic import parse_filepath, get_uuid
from utils.misc.settings import settings

files_router = APIRouter()
agents_router = APIRouter()
requests_router = APIRouter()
downloads_router = APIRouter()
callback_router = APIRouter()


logger = LogHelper.get_logger(__name__)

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

    cred_helper = CredentialHelperProvider.get_helper(CREDENTIAL_HELPER_TYPE)
    _, basename, suffix = parse_filepath(filename)

    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    filepath = f"{get_uuid()}{suffix}"
    key = cos_helper.get_key(
        storage_type=CosStorageType.DIRECT if is_public else CosStorageType.PRIVATE,
        user_id=userid,
        ai_name=EMPTY_STR,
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
    cred = cred_helper.get_credential(
        Name="aipack-client",
        Policy=policy_str,
        DurationSeconds = 10 * MINUTE_SEC,
    )
    bucket = settings.tencent_cloud.cos.direct_bucket_name if is_public else settings.tencent_cloud.cos.private_bucket_name
    permission = UploadPermission(
        cos_bucket=bucket,
        key=key,
        expired_at=datetime.datetime.now() + datetime.timedelta(seconds=10 * MINUTE_SEC),
        token=cred.token,
        secret_id=cred.secret_id,
        secret_key=cred.secret_key,
    )

    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    db_helper.create_upload(
        upload_path=key,
        user_id=userid,
        origin_name=filename,
        is_public=Bool.TRUE if is_public else Bool.FALSE,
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

    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)
    for record in events["Records"]:
        event_name: str = record["event"]["eventName"]
        if not event_name.startswith("cos:ObjectCreated:"):
            logger.warning(f"event_name: {event_name} not valid.", extra=data)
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
            if upload is None or upload.status != UploadStatus.UPLOADING:
                logger.warning(f"key: {key}, upload: {upload} not valid.", extra=data)
                continue

            _, basename, suffix = parse_filepath(key)
            db_helper.update_status_by_path(
                upload_path=key,
                status=UploadStatus.COMPLETED
            )
            db_helper.create_file(
                user_id=upload.user_id,
                filename=upload.origin_name,
                filepath=f"{basename}{suffix}",
                is_public=Bool.FALSE,
            )
        elif bucket_name == "aipack-direct":
            upload = db_helper.get_upload_by_path(key)
            if upload is None or upload.status != UploadStatus.UPLOADING:
                logger.warning(f"key: {key}, upload: {upload} not valid.", extra=data)
                continue

            _, basename, suffix = parse_filepath(key)
            db_helper.update_status_by_path(
                upload_path=key,
                status=UploadStatus.UPLOADING
            )
            db_helper.create_file(
                user_id=upload.user_id,
                filename=upload.origin_name,
                filepath=f"{basename}{suffix}",
                is_public=Bool.TRUE
            )
        else:
            logger.warning(f"key: {key}, bucket_name: {bucket_name} not valid.", extra=data)
            continue


@files_router.delete("/private/{file_id}", response_model=ResponseVo[str])
def delete_private(file_id: int, current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)

    file = db_helper.get_file_by_id(file_id)
    if file is None:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)
    if file.user_id != current_user.user_id or file.is_public == Bool.FALSE:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    db_helper.delete_file(file_id)
    return ResponseVo.success(data="File deleted successfully")


@files_router.delete("/public/{file_id}", response_model=ResponseVo[str])
def delete_public(file_id: int, current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)

    file = db_helper.get_file_by_id(file_id)
    if file is None:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)
    if file.user_id != current_user.user_id or file.is_public == Bool.TRUE:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    db_helper.delete_file(file_id)
    return ResponseVo.success(data="File deleted successfully")


@files_router.get("/private", response_model=ResponseVo[List[FileResponse]])
def list_private(current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    files = db_helper.get_files(user_id=current_user.user_id, is_public=Bool.FALSE, is_deleted=Bool.FALSE, created_at_desc=True)
    return ResponseVo.silent_success(data=files)


@files_router.get("/public", response_model=ResponseVo[List[FileResponse]])
def list_public(current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    files = db_helper.get_files(user_id=current_user.user_id, is_public=Bool.TRUE, is_deleted=Bool.FALSE, created_at_desc=True)
    return ResponseVo.silent_success(data=files)


@agents_router.post("/interview-analysis", response_model=ResponseVo[RequestInfo])
def run_interview_analysis(
        request: InterviewAnalysisAgentRequest,
        background_tasks: BackgroundTasks,
        current_user: User = Depends(get_current_user),
):
    record_cos_id = request.record_cos_id

    agent = InterviewAnalysisAgent()
    request_id = get_uuid()
    agent_state = InterviewAnalysisInputState(
        record_cos_id=record_cos_id,
    )
    agent_context = BaseContext(
        root=request_id,
        parent=request_id,
        request_id=request_id,
        user_id=current_user.user_id,
        ai_name=agent.name(),
        state_version=INTERVIEW_ANALYSIS_STATE_VERSION,
    )
    configurable = RunnableConfigConfigurable(
        thread_id=request_id,
    )
    config = RunnableConfig()

    def start_task():
        agent.invoke(agent_state, agent_context, config, configurable, raise_exceptions=False)

    background_tasks.add_task(start_task)

    return ResponseVo.success(data=RequestInfo(id=request_id))


@agents_router.post("/paper-translate", response_model=ResponseVo[RequestInfo])
def run_paper_translate(
        request: PaperTranslateAgentRequest,
        background_tasks: BackgroundTasks,
        current_user: User = Depends(get_current_user),
):
    pdf_cos_id = request.pdf_cos_id

    agent = PaperTranslateAgent()
    request_id = get_uuid()
    agent_state = PaperTranslateInputState(
        pdf_cos_id=pdf_cos_id,
    )
    agent_context = BaseContext(
        root=request_id,
        parent=request_id,
        request_id=request_id,
        user_id=current_user.user_id,
        ai_name=agent.name(),
        state_version=PAPER_TRANSLATE_STATE_VERSION,
    )
    config = RunnableConfig()
    configurable = RunnableConfigConfigurable(
        thread_id=request_id,
    )

    def start_task():
        agent.invoke(agent_state, agent_context, config, configurable, raise_exceptions=False)

    background_tasks.add_task(start_task)

    return ResponseVo.success(data=request_id)


@agents_router.get("/archives", response_model=ResponseVo[List[ArchiveResponse]])
def list_archives(request_id: str, current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    archives = db_helper.get_archives(user_id=current_user.user_id, request_id=request_id, created_at_desc=True)
    return ResponseVo.silent_success(archives)


@agents_router.get("/results", response_model=ResponseVo[List[ResultResponse]])
def list_results(request_id: str, current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    results = db_helper.get_results(user_id=current_user.user_id, request_id=request_id, created_at_desc=True)
    return ResponseVo.silent_success(results)


@requests_router.get("/", response_model=ResponseVo[List[RequestResponse]])
def list_requests(current_user: User = Depends(get_current_user)):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    requests = db_helper.get_requests(user_id=current_user.user_id, is_root=Bool.TRUE, is_deleted=Bool.FALSE, created_at_desc=True)
    return ResponseVo.silent_success(requests)


@downloads_router.get("/archives/{archive_id}", response_model=ResponseVo[DownloadInfo])
def download_archive_info(archive_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    archive = db_helper.get_archive_by_id(archive_id)

    if not archive:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if archive.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    download_url = cos_helper.get_presigned_url(
        storage_type=CosStorageType.ARCHIVE,
        user_id=archive.user_id,
        ai_name=archive.ai_name,
        filename=archive.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/results/{result_id}", response_model=ResponseVo[DownloadInfo])
def download_result_info(result_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    result = db_helper.get_result_by_id(result_id)

    if not result:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if result.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    download_url = cos_helper.get_presigned_url(
        storage_type=CosStorageType.RESULT,
        user_id=result.user_id,
        ai_name=result.ai_name,
        filename=result.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/private/{file_id}", response_model=ResponseVo[DownloadInfo])
def download_private_info(file_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    file = db_helper.get_file_by_id(file_id)

    if not file or file.is_public != Bool.FALSE:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if file.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    download_url = cos_helper.get_presigned_url(
        storage_type=CosStorageType.PRIVATE,
        user_id=file.user_id,
        ai_name=EMPTY_STR,
        filename=file.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))


@downloads_router.get("/public/{file_id}", response_model=ResponseVo[DownloadInfo])
def download_public_info(file_id: int, current_user: User = Depends(get_current_user)):
    userid = current_user.user_id

    # Get archive info from database
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    file = db_helper.get_file_by_id(file_id)

    if not file or file.is_public != Bool.TRUE:
        raise AIPackException(StatusCode.FILE_NOT_FOUND)

    # Verify ownership
    if file.user_id != userid:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    # Load file from COS
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    download_url = cos_helper.get_presigned_url(
        storage_type=CosStorageType.DIRECT,
        user_id=file.user_id,
        ai_name=EMPTY_STR,
        filename=file.file_path,
        method=HTTP_METHOD_GET,
        expired=5 * MINUTE_SEC,
    )
    return ResponseVo.success(data=DownloadInfo(download_url=download_url))
