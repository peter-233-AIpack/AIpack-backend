import operator
from typing import List

from pydantic import BaseModel, Field
from typing_extensions import TypedDict, Annotated


class Paragraph(BaseModel):
    """段落类"""
    id: Annotated[int, ...] = Field(default=-1, description="段落ID")
    content: Annotated[str, ...] = Field(default="", description="段落内容")


class ParagraphWorkerState(BaseModel):
    """段落状态类"""
    paragraph: Annotated[Paragraph, ...] = Field(default=Paragraph(), description="段落状态")


class PaperTranslateOverallState(BaseModel):
    """论文翻译状态类"""
    pdf_cos_id: Annotated[int, ...] = Field(default=-1, description="PDF文件在COS Private的ID")
    task_id: Annotated[str, ...] = Field(default="", description="任务ID")
    markdown_content: Annotated[str, ...] = Field(default="", description="转换后的Markdown内容")
    translated_paragraphs: Annotated[List[Paragraph], operator.add] = Field(default_factory=list,
                                                                            description="翻译后的段落列表")
    translated_text: Annotated[str, ...] = Field(default="", description="翻译后的文本")


class PaperTranslateInputState(BaseModel):
    """论文翻译输入状态类"""
    pdf_cos_id: Annotated[int, ...] = Field(default=-1, description="PDF文件在COS Private的ID")


class PaperTranslateOutputState(BaseModel):
    """论文翻译输出状态类"""
    translated_text: Annotated[str, ...] = Field(default="", description="翻译后的文本")
