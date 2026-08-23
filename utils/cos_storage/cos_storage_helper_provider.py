from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, BaseCosStorageHelperBuilder
from utils.cos_storage.tencent_cos_storage_helper import TencentCosStorageHelperBuilder
from utils.cos_storage.test_mode_cos_storage_helper import TestModeCosStorageHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

builders: tuple[BaseCosStorageHelperBuilder, ...] = (
    TencentCosStorageHelperBuilder(),
    TestModeCosStorageHelperBuilder(),
)

name_builder_dict: dict[str, BaseCosStorageHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class CosStorageHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseCosStorageHelper:
        if settings.test_mode:
            helper_name = "test-mode"
        scope = settings.get_helper_scope("cos_storage", helper_name)
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"Unknown cos storage helper name: {helper_name}")
        builder = name_builder_dict[helper_name]
        return builder.create(**scope, **kwargs)
