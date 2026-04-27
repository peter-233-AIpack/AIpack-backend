import datetime as dt
from typing import override

from utils.credential.base_credential_helper import BaseCredentialHelper, BaseCredentialHelperBuilder, Cred


class TestModeCredentialHelper(BaseCredentialHelper):
    @override
    def get_credential(self, **kwargs) -> Cred:
        expired_dt = dt.datetime(2099, 1, 1, tzinfo=dt.UTC)
        return Cred(
            secret_id="test-mode-secret-id",
            secret_key="test-mode-secret-key",
            token="test-mode-token",
            expired_unix=int(expired_dt.timestamp()),
            expired_datetime=expired_dt.isoformat(),
        )


helper = TestModeCredentialHelper()


class TestModeCredentialHelperBuilder(BaseCredentialHelperBuilder):
    @override
    def name(self) -> str:
        return "test-mode"

    @override
    def create(self, **kwargs) -> BaseCredentialHelper:
        return helper

