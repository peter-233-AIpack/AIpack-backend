from pydantic import BaseModel
from typing import Optional
import datetime

class UploadPermission(BaseModel):
    cos_bucket: str
    key: str
    expired_at: datetime.datetime
    token: str
    secret_id: str
    secret_key: str

class FileBase(BaseModel):
    file_name: str
    file_path: str

class FileCreate(BaseModel):
    file_name: str
    file_path: str
    is_public: int = 0

class FileResponse(FileBase):
    file_id: int
    user_id: int
    created_at: datetime.datetime
    is_deleted: int
    cos_cleanup_completed_at: Optional[datetime.datetime]

    class Config:
        from_attributes = True

class ArchiveResponse(BaseModel):
    archive_id: int
    user_id: int
    ai_name: str
    request_id: str
    file_name: str
    file_path: str
    created_at: datetime.datetime
    is_deleted: int

    class Config:
        from_attributes = True

class ResultResponse(BaseModel):
    result_id: int
    user_id: int
    ai_name: str
    request_id: str
    file_name: str
    file_path: str
    created_at: datetime.datetime
    is_deleted: int

    class Config:
        from_attributes = True

class RequestResponse(BaseModel):
    id: int
    request_id: str
    user_id: int
    status: int
    begin: str
    begin_ainame: Optional[str]
    created_at: datetime.datetime
    completed_at: Optional[datetime.datetime]
    is_deleted: int

    class Config:
        from_attributes = True

class InterviewAnalysisAgentRequest(BaseModel):
    record_cos_id: int

class PaperTranslateAgentRequest(BaseModel):
    pdf_cos_id: int

class RequestInfo(BaseModel):
    id: str

class DownloadInfo(BaseModel):
    download_url: str

class CosCallbackTo(BaseModel):
    signature: str
    data: dict

