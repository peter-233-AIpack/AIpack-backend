from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from utils.llm.base_llm_builder import BaseLLMBuilder
from utils.misc.settings import settings

secret_key = settings.llm.openrouter.api_key
llm = ChatOpenAI(
    model="google/gemini-2.5-flash",
    api_key=secret_key,
    base_url="https://openrouter.ai/api/v1",
    reasoning_effort="high"
)


class Gemini25FlashLLMBuilder(BaseLLMBuilder):
    def name(self) -> str:
        return "gemini-2.5-flash"

    def create(self) -> BaseChatModel:
        """
        复用已经创建的llm实例

        Returns:
            BaseChatModel: 已经创建的llm实例

        """
        return llm
