from utils.asr.base_asr_helper import BaseAsrHelper, BaseAsrHelperBuilder
from utils.asr.tencent_asr_helper import TencentAsrHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode

builders: tuple[BaseAsrHelperBuilder, ...] = (
    TencentAsrHelperBuilder(),
)

name_builder_dict: dict[str, BaseAsrHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class AsrHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseAsrHelper:
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND, message=f"{helper_name} for AsrHelper not found.")
        builder = name_builder_dict[helper_name]
        return builder.create(**kwargs)
