from abc import ABC, abstractmethod

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from loguru import logger

from utils.rate_limiter import BaseRateLimiter, RateLimiterExecutor, ConcurrentRateLimiter, QPSRateLimiter

SECOND_MILLI = 1000
MINUTE_MILLI = 60 * SECOND_MILLI
HOUR_MILLI = 60 * MINUTE_MILLI
DAY_MILLI = 24 * HOUR_MILLI


class BaseLLMInfo(ABC):
    def __init__(self, conf: dict):
        self.conf = conf
        self.rate_limiter_executor = self.get_ratelimiter_executor()

    @abstractmethod
    def create(self) -> BaseChatModel:
        pass

    @abstractmethod
    def get_ratelimiter_executor(self) -> RateLimiterExecutor:
        pass

    def acquire(self) -> BaseChatModel | None:
        self.rate_limiter_executor.acquire()
        return self.create()

    def release(self) -> None:
        self.rate_limiter_executor.release()


class DefaultLLMInfo(BaseLLMInfo):
    def __init__(self, conf: dict):
        super().__init__(conf)

    def create(self) -> BaseChatModel:
        OPENROUTER_API_KEY = self.conf.get('openrouter_api_key')
        llm = ChatOpenAI(
            model="qwen/qwen3-coder:free",
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            reasoning_effort="high"
        )
        return llm

    def get_ratelimiter_executor(self) -> RateLimiterExecutor:
        return RateLimiterExecutor([
            ConcurrentRateLimiter(8),
            QPSRateLimiter(MINUTE_MILLI, 18),
            QPSRateLimiter(DAY_MILLI, 980),
        ])


class Deepseek32SpecialLLMInfo(BaseLLMInfo):
    def __init__(self, conf: dict):
        super().__init__(conf)

    def create(self) -> BaseChatModel:
        OPENROUTER_API_KEY = self.conf.get('openrouter_api_key')
        llm = ChatOpenAI(
            model="deepseek/deepseek-v3.2-speciale",
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            reasoning_effort="high"
        )
        return llm

    def get_ratelimiter_executor(self) -> RateLimiterExecutor:
        return RateLimiterExecutor([
            ConcurrentRateLimiter(8),
            QPSRateLimiter(MINUTE_MILLI, 18),
            QPSRateLimiter(DAY_MILLI, 980),
        ])


class Grok4Fast(BaseLLMInfo):
    def __init__(self, conf: dict):
        super().__init__(conf)

    def create(self) -> BaseChatModel:
        OPENROUTER_API_KEY = self.conf.get('openrouter_api_key')
        llm = ChatOpenAI(
            model="x-ai/grok-4-fast",
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            reasoning_effort="high"
        )
        return llm

    def get_ratelimiter_executor(self) -> RateLimiterExecutor:
        return RateLimiterExecutor([
            ConcurrentRateLimiter(8),
            QPSRateLimiter(MINUTE_MILLI, 18),
            QPSRateLimiter(DAY_MILLI, 980),
        ])


class Gemini25Flash(BaseLLMInfo):
    def __init__(self, conf: dict):
        super().__init__(conf)

    def create(self) -> BaseChatModel:
        OPENROUTER_API_KEY = self.conf.get('openrouter_api_key')
        llm = ChatOpenAI(
            model="google/gemini-2.5-flash",
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            reasoning_effort="high"
        )
        return llm

    def get_ratelimiter_executor(self) -> RateLimiterExecutor:
        return RateLimiterExecutor([
            ConcurrentRateLimiter(8),
            QPSRateLimiter(MINUTE_MILLI, 18),
            QPSRateLimiter(DAY_MILLI, 980),
        ])


class LLMPool:
    def __init__(self, conf: dict):
        self.conf = conf

        self.group_model_map = {
            "default": DefaultLLMInfo(self.conf),
            "deepseek3.2-special": Deepseek32SpecialLLMInfo(self.conf),
            "grok4-fast": Grok4Fast(self.conf),
            "gemini-2.5-flash": Gemini25Flash(self.conf),
        }

    def get_base_llm(self, group_name: str) -> BaseChatModel | None:
        if group_name in self.group_model_map:
            return self.group_model_map[group_name].acquire()
        else:
            logger.warning(f"group_name {group_name} not found in group_model_map, use default model[grok].")
            return self.group_model_map["default"].acquire()

    def release_base_llm(self, group_name: str) -> None:
        if group_name in self.group_model_map:
            self.group_model_map[group_name].release()
        else:
            logger.warning(f"group_name {group_name} not found in group_model_map, skip release.")
            self.group_model_map["default"].release()
