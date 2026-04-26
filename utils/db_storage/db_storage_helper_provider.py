from utils.db_storage.base_db_storage_helper import BaseDbStorageHelper, BaseDbStorageHelperBuilder
from utils.db_storage.mysql_db_storage_helper import MysqlDbStorageHelperBuilder
from utils.misc.exceptions import AIPackException, StatusCode

builders: tuple[BaseDbStorageHelperBuilder, ...] = (
    MysqlDbStorageHelperBuilder(),
)

name_builder_dict: dict[str, BaseDbStorageHelperBuilder] = {
    builder.name(): builder for builder in builders
}

class DbStorageHelperProvider:
    @staticmethod
    def get_helper(helper_name: str, **kwargs) -> BaseDbStorageHelper:
        if helper_name not in name_builder_dict:
            raise AIPackException(
                StatusCode.HELPER_NOT_FOUND,
                f"DbStorageHelperProvider: helper_name={helper_name} not found"
            )
        return name_builder_dict[helper_name].create(**kwargs)
