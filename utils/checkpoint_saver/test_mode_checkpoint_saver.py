from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver

from utils.checkpoint_saver.base_cs_builder import BaseCheckpointSaverBuilder

saver = InMemorySaver()


class TestModeCheckpointSaverBuilder(BaseCheckpointSaverBuilder):
    def name(self) -> str:
        return "test-mode"

    def create(self, **kwargs) -> BaseCheckpointSaver:
        return saver
