from abc import abstractmethod

from pydantic import BaseModel
from tencentcloud.common.credential import Credential
from tencentcloud.sts.v20180813.models import GetFederationTokenRequest
from tencentcloud.sts.v20180813.sts_client import StsClient

from utils.helpers.cos_storage_helper import TencentCloudRegion
from utils.utils import settings

secret_key = settings.tencent_cloud.secret_key
secret_id = settings.tencent_cloud.secret_id


class Cred(BaseModel):
    """
    临时凭证
    """
    secret_key: str
    secret_id: str
    token: str
    expired_unix: int
    expired_datetime: str


class CredentialHelper:
    @abstractmethod
    def get_cred(self, params: dict = None) -> Cred:
        pass


class TencentCredentialHelper(CredentialHelper):
    def __init__(self):
        super().__init__()
        self.credential = Credential(secret_id, secret_key)
        self.client = StsClient(self.credential, TencentCloudRegion.AP_BEIJING)

    def get_cred(self, params: dict = None) -> Cred:
        """
        获取腾讯云临时凭证, 参考: https://cloud.tencent.com/document/product/1312/48195

        :param params:
        {
            "Name": 调用方，string
            "Policy": CAM策略，string
            "DurationSeconds": 过期时间，int
        }
        """
        req = GetFederationTokenRequest()
        req.Name = params["Name"]
        req.Policy = params["Policy"]
        req.DurationSeconds = params["DurationSeconds"]
        resp = self.client.GetFederationToken(req)

        cred = Cred(
            secret_key=resp.Credentials.TmpSecretKey,
            secret_id=resp.Credentials.TmpSecretId,
            token=resp.Credentials.Token,
            expired_unix=resp.ExpiredTime,
            expired_datetime=resp.Expiration,
        )
        return cred
