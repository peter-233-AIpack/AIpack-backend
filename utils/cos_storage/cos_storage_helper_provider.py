from utils.cos_storage.base_cos_storage_helper import BaseCosStorageHelper, BaseCosStorageHelperBuilder
from utils.cos_storage.tencent_cos_storage_helper import TencentCosStorageHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode

builders: tuple[BaseCosStorageHelperBuilder, ...] = (
    TencentCosStorageHelperBuilder(),
)

name_builder_dict: dict[str, BaseCosStorageHelperBuilder] = {
    builder.name(): builder for builder in builders
}


class CosStorageHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseCosStorageHelper:
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"Unknown cos storage helper name: {helper_name}")
        builder = name_builder_dict[helper_name]
        return builder.create(**kwargs)
