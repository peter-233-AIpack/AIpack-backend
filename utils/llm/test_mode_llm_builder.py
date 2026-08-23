from __future__ import annotations

from typing import Any, override, get_args, get_origin

from langchain_core.messages import AIMessage
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from utils.llm.base_llm_builder import BaseLLMBuilder


def _default_for_annotation(ann: Any) -> Any:
    origin = get_origin(ann)
    if origin in (list,):
        return []
    if origin in (dict,):
        return {}

    # Optional[T]
    if origin is None and ann is None:
        return None

    if ann is str:
        return ""
    if ann is int:
        return 0
    if ann is float:
        return 0.0
    if ann is bool:
        return False

    # Union / Optional
    if origin is None:
        return None
    if origin is type(None):
        return None
    if origin is list:
        return []
    if origin is dict:
        return {}
    if origin is tuple:
        return ()
    if origin is set:
        return set()

    args = get_args(ann)
    if args:
        # 取第一个可用的默认
        for a in args:
            if a is type(None):
                continue
            v = _default_for_annotation(a)
            if v is not None:
                return v
        return None

    return None


def _make_default_schema_instance(schema: Any) -> Any:
    if isinstance(schema, type) and issubclass(schema, BaseModel):
        payload: dict[str, Any] = {}
        for name, field in schema.model_fields.items():
            if not field.is_required():
                continue
            payload[name] = _default_for_annotation(field.annotation)
        try:
            return schema(**payload)
        except Exception:
            # 最后兜底：即使校验失败，也要保证属性可访问
            return schema.model_construct(**payload)

    # 非 Pydantic schema：尽量构造一个实例
    try:
        return schema()
    except Exception:
        return None


class _StructuredOutputWrapper:
    def __init__(self, base_llm: "TestModeChatModel", schema: Any, include_raw: bool):
        self._base_llm = base_llm
        self._schema = schema
        self._include_raw = include_raw

    def invoke(self, input: Any, **kwargs) -> dict[str, Any]:
        raw = self._base_llm.invoke(input, **kwargs)
        parsed = _make_default_schema_instance(self._schema)
        if not self._include_raw:
            return {"parsed": parsed}
        return {
            "parsed": parsed,
            "raw": raw,
            "parsing_error": None,
        }


class TestModeChatModel:
    """用于本地调试的假 LLM：不触网、输出确定性。"""

    def invoke(self, input: Any, **kwargs) -> AIMessage:
        return AIMessage(content="test-mode llm output")

    def with_structured_output(self, schema: Any, include_raw: bool = False, **kwargs) -> _StructuredOutputWrapper:
        return _StructuredOutputWrapper(self, schema=schema, include_raw=include_raw)


llm = TestModeChatModel()


class TestModeLLMBuilder(BaseLLMBuilder):
    @override
    def name(self) -> str:
        return "test-mode"

    @override
    def create(self) -> BaseChatModel:
        # 运行时主要依赖 invoke/with_structured_output；这里返回结构兼容的对象即可
        return llm  # type: ignore[return-value]

