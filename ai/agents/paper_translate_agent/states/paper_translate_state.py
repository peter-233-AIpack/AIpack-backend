import operator
from typing import List

from typing_extensions import TypedDict, Annotated

from ai.agents.base_agent import BaseState


class Paragraph(TypedDict):
    """段落类"""
    # 段落内容
    id: Annotated[int, ...]
    content: Annotated[str, ...]


class ParagraphState(BaseState):
    """段落状态类"""
    # 段落内容
    paragraph: Annotated[Paragraph, ...]


class PaperTranslateState(BaseState):
    """论文翻译状态类"""
    # PDF文件在COS Private的ID(input)
    pdf_cos_id: Annotated[int, ...]

    # 任务ID（用于腾讯云API）
    task_id: Annotated[str, ...]

    # 转换后的Markdown内容
    markdown_content: Annotated[str, ...]

    # 翻译后的段落列表
    translated_paragraphs: Annotated[List[Paragraph], operator.add]

    # 翻译后的文本
    translated_text: Annotated[str, ...]

