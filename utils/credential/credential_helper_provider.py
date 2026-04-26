from utils.credential.base_credential_helper import BaseCredentialHelper, BaseCredentialHelperBuilder
from utils.credential.tencent_credential_helper import TencentCredentialHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode

builders: tuple[BaseCredentialHelperBuilder, ...] = (
    TencentCredentialHelperBuilder(),
)

name_builder_dict: dict[str, BaseCredentialHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class CredentialHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseCredentialHelper:
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"Unknown credential helper name: {helper_name}")
        builder = name_builder_dict[helper_name]
        return builder.create(**kwargs)
