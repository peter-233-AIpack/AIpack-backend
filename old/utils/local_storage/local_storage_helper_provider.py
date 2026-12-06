from utils.local_storage.base_local_storage_helper import BaseLocalStorageHelper, BaseLocalStorageHelperBuilder
from utils.local_storage.local_storage_helper_v1 import LocalStorageHelperV1Builder
from utils.local_storage.test_mode_local_storage_helper import TestModeLocalStorageHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

builders: tuple[BaseLocalStorageHelperBuilder, ...] = (
    LocalStorageHelperV1Builder(),
    TestModeLocalStorageHelperBuilder(),
)

name_builder_dict = {}
for builder in builders:
    name_builder_dict[builder.name()] = builder


class LocalStorageHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseLocalStorageHelper:
        """
        获取指定名称的本地存储助手实例。

        Args:
            helper_name: 本地存储助手的名称。

        Returns:
            对应的本地存储助手实例。

        """
        if settings.test_mode:
            helper_name = "test-mode"
        scope = settings.get_helper_scope("local_storage", helper_name)
        if helper_name not in name_builder_dict:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND, message=f"未找到名称为{helper_name}的本地存储助手")
        builder = name_builder_dict[helper_name]
        return builder.create(**scope, **kwargs)
