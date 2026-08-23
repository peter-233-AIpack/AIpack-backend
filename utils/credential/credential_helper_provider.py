from utils.credential.base_credential_helper import BaseCredentialHelper, BaseCredentialHelperBuilder
from utils.credential.tencent_credential_helper import TencentCredentialHelperBuilder
from utils.credential.test_mode_credential_helper import TestModeCredentialHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

builders: tuple[BaseCredentialHelperBuilder, ...] = (
    TencentCredentialHelperBuilder(),
    TestModeCredentialHelperBuilder(),
)

name_builder_dict: dict[str, BaseCredentialHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class CredentialHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseCredentialHelper:
        if settings.test_mode:
            helper_name = "test-mode"
        scope = settings.get_helper_scope("credential", helper_name)
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"Unknown credential helper name: {helper_name}")
        builder = name_builder_dict[helper_name]
        return builder.create(**scope, **kwargs)
