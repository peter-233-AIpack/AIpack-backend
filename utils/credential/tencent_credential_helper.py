from typing import override, Any

from tencentcloud.common.credential import Credential
from tencentcloud.sts.v20180813.models import GetFederationTokenRequest
from tencentcloud.sts.v20180813.sts_client import StsClient

from utils.credential.base_credential_helper import BaseCredentialHelper, Cred, BaseCredentialHelperBuilder


class TencentCredentialHelper(BaseCredentialHelper):
    def __init__(self, **kwargs):
        """
        kwargs: secret_id, secret_key, token, region
        """
        super().__init__(**kwargs)
        self.secret_id = kwargs.get("secret_id")
        self.secret_key = kwargs.get("secret_key")
        self.token = kwargs.get("token", None)
        self.region = kwargs.get("region")
        self.credential = Credential(self.secret_id, self.secret_key, self.token)
        self.client = StsClient(self.credential, self.region)

    @override
    def get_credential(self, **kwargs) -> Cred:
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
        req.Name = kwargs["Name"]
        req.Policy = kwargs["Policy"]
        req.DurationSeconds = kwargs["DurationSeconds"]
        resp = self.client.GetFederationToken(req)

        cred = Cred(
            secret_key=resp.Credentials.TmpSecretKey,
            secret_id=resp.Credentials.TmpSecretId,
            token=resp.Credentials.Token,
            expired_unix=resp.ExpiredTime,
            expired_datetime=resp.Expiration,
        )
        return cred


kwargs_helper_dict: dict[dict[str, Any], TencentCredentialHelper] = dict()


class TencentCredentialHelperBuilder(BaseCredentialHelperBuilder):
    @override
    def name(self) -> str:
        return "tencent"

    @override
    def create(self, **kwargs) -> TencentCredentialHelper:
        """
        kwargs: secret_id, secret_key, token, region
        """
        if kwargs not in kwargs_helper_dict:
            kwargs_helper_dict[kwargs] = TencentCredentialHelper(**kwargs)
        return kwargs_helper_dict[kwargs]
