import operator
from typing import TypedDict, Annotated, List

from ai.agents.base_agent import BaseState


class Paragraph(TypedDict):
    """
    段落数据结构
    """
    # 段落序号，从1开始递增
    id: Annotated[int, ...]
    # 段落总结，段落内容的简洁描述
    summary: Annotated[str, ...]
    # 段落原始文本内容
    text: Annotated[str, ...]


class RawParagraphState(BaseState):
    # 原始段落文本
    paragraph: Annotated[Paragraph, ...]


class TranscribePolishState(BaseState):
    # 1. 原始记录文本(input)
    raw_transcribe_text: Annotated[str, ...]

    # 2. 原始记录段落列表
    raw_paragraphs: Annotated[list[Paragraph], operator.add]

    # 3. polished each paragraph group
    polished_paragraphs: Annotated[list[Paragraph], operator.add]

    # 4. 最终校正后的段落文本
    final_polish_transcribe_text: Annotated[str, ...]
