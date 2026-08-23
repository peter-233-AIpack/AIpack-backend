import json
from typing import override, Any

from tencentcloud.common.credential import Credential
from tencentcloud.sts.v20180813.models import GetFederationTokenRequest
from tencentcloud.sts.v20180813.sts_client import StsClient

from utils.credential.base_credential_helper import BaseCredentialHelper, Cred, BaseCredentialHelperBuilder


class TencentCredentialHelper(BaseCredentialHelper):
    def __init__(self, *, secret_id: str, secret_key: str, region: str = "ap-beijing", token: str | None = None, **kwargs):
        """
        kwargs: secret_id, secret_key, token, region
        """
        super().__init__(**kwargs)
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.token = token
        self.region = region
        self.credential = Credential(self.secret_id, self.secret_key, self.token)
        self.client = StsClient(self.credential, self.region)

    @override
    def get_credential(self, **kwargs) -> Cred:
        """
        获取腾讯云临时凭证, 参考: https://cloud.tencent.com/document/product/1312/48195

        Params:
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

class TencentCredentialHelperBuilder(BaseCredentialHelperBuilder):
    @override
    def name(self) -> str:
        return "tencent"

    @override
    def create(self, **kwargs) -> TencentCredentialHelper:
        """
        kwargs: secret_id, secret_key, token, region
        """
        secret_id = kwargs["secret_id"]
        secret_key = kwargs["secret_key"]
        region = kwargs.get("region", "ap-beijing")
        token = kwargs.get("token")

        cache_key = (secret_id, secret_key, region, token)
        if not hasattr(self, "_cache"):
            self._cache = {}
        cache: dict[tuple[str, str, str, str | None], TencentCredentialHelper] = self._cache
        if cache_key not in cache:
            cache[cache_key] = TencentCredentialHelper(
                secret_id=secret_id,
                secret_key=secret_key,
                region=region,
                token=token,
            )
        return cache[cache_key]
