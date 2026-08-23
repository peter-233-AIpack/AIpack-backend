from langgraph.checkpoint.base import BaseCheckpointSaver

from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder
from utils.checkpoint_saver.mysql_cs_builder import MysqlCheckpointSaverBuilder
from utils.checkpoint_saver.sqlite_cs_builder import SqliteCheckpointSaverBuilder
from utils.checkpoint_saver.test_mode_checkpoint_saver import TestModeCheckpointSaverBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

cs_builders: tuple[BaseCheckpointSaverBuilder, ...] = (
    SqliteCheckpointSaverBuilder(),
    MysqlCheckpointSaverBuilder(),
    TestModeCheckpointSaverBuilder(),
)

name_builder_dict = {
    builder.name(): builder for builder in cs_builders
}


class CheckpointSaverProvider:
    @staticmethod
    def get_saver(group_name: str) -> BaseCheckpointSaver:
        """
        获取指定分组的CheckpointSaver，每次获取的是复用的实例

        Args:
            group_name: CheckpointSaver分组名称

        Returns:
            BaseCheckpointSaver: 对应的CheckpointSaver实例

        """
        if settings.test_mode:
            group_name = "test-mode"
        scope = settings.get_helper_scope("checkpoint_saver", group_name)
        if group_name in name_builder_dict:
            builder = name_builder_dict[group_name]
            return builder.create(**scope)
        else:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND,
                                  message=f"Checkpoint saver for group {group_name} not found.")
