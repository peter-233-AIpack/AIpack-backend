from utils.asr.base_asr_helper import BaseAsrHelper, BaseAsrHelperBuilder
from utils.asr.tencent_asr_helper import TencentAsrHelperBuilder
from utils.asr.test_mode_asr_helper import TestModeAsrHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

builders: tuple[BaseAsrHelperBuilder, ...] = (
    TencentAsrHelperBuilder(),
    TestModeAsrHelperBuilder(),
)

name_builder_dict: dict[str, BaseAsrHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class AsrHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseAsrHelper:
        if settings.test_mode:
            helper_name = "test-mode"
        scope = settings.get_helper_scope("asr", helper_name)
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND, message=f"{helper_name} for AsrHelper not found.")
        builder = name_builder_dict[helper_name]
        return builder.create(**scope, **kwargs)
