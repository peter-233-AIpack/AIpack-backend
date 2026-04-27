from langchain_core.language_models import BaseChatModel

from utils.llm.base_llm_builder import BaseLLMBuilder
from utils.llm.deepseek32special_llm_builder import Deepseek32SpecialLLMBuilder
from utils.llm.gemini25flash_llm_builder import Gemini25FlashLLMBuilder
from utils.llm.grok4fast_llm_builder import Grok4FastLLMBuilder
from utils.llm.test_mode_llm_builder import TestModeLLMBuilder
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

llm_builders: tuple[BaseLLMBuilder, ...] = (
    Deepseek32SpecialLLMBuilder(),
    Grok4FastLLMBuilder(),
    Gemini25FlashLLMBuilder(),
    TestModeLLMBuilder(),
)

name_builder_dict = {
    builder.name(): builder for builder in llm_builders
}


class LLMProvider:
    @staticmethod
    def get_llm(group_name: str) -> BaseChatModel:
        """
        获取指定分组的LLM，每次获取的都是新的实例

        Args:
            group_name: LLM分组名称

        Returns:
            BaseChatModel: 对应的LLM实例

        """
        if settings.test_mode:
            group_name = "test-mode"
        if group_name in name_builder_dict:
            builder = name_builder_dict[group_name]
            return builder.create()
        else:
            raise AIPackException(StatusCode.HELPER_NOT_FOUND, message=f"LLM for group {group_name} not found.")
