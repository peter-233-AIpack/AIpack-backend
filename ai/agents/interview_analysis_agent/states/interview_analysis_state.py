from typing import List, Dict, Any, NotRequired, Literal
from pydantic import BaseModel, Field
from typing_extensions import TypedDict, Annotated


class InterviewSentence(BaseModel):
    """一个面试句子，包含句子文本和句子类型。"""
    role: Annotated[str, ...] = Field(default="", description="角色")
    text: Annotated[str, ...] = Field(default="", description="句子文本")


class InterviewQA(BaseModel):
    """一个面试问题和对应的回答。"""
    id: Annotated[int, ...] = Field(default=0, description="问题ID")
    type: Annotated[Literal["Personal", "Project", "Specialization"], ...] = Field(default="Personal",
                                                                                   description="问题类型")
    context: Annotated[str, ...] = Field(default="", description="问题上下文")
    question_summary: Annotated[str, ...] = Field(default="", description="问题摘要")
    candidate_answer: Annotated[str, ...] = Field(default="", description="候选人回答")


class EvaluationMetric(BaseModel):
    """单个评估指标。"""
    accuracy: Annotated[str, ...] = Field(default="", description="准确程度")
    completeness: Annotated[str, ...] = Field(default="", description="完整程度")


class InterviewQAEvaluate(BaseModel):
    """一个面试问题的建议回答，包含问题的详细信息。"""
    question_id: Annotated[int, ...] = Field(default=-1, description="问题ID")
    suggest_answer: Annotated[str, ...] = Field(default="", description="建议答案")


class InterviewAnalysisOverallState(BaseModel):
    """面试分析的总状态，包含所有相关信息。"""
    record_cos_id: Annotated[int, ...] = Field(default=0, description="原始记录文件COS ID")
    transcript: Annotated[str, ...] = Field(default="", description="转录文本")
    formatted_transcript: Annotated[List[InterviewSentence], ...] = Field(default_factory=list,
                                                                          description="格式化后的转录文本")
    extracted_qa: Annotated[List[InterviewQA], ...] = Field(default_factory=list, description="提取的问答对")
    answer_evaluations: Annotated[List[InterviewQAEvaluate], ...] = Field(default_factory=list,
                                                                          description="答案评估结果列表")
    markdown_document: Annotated[str, ...] = Field(default="", description="生成的markdown文档")


class InterviewAnalysisInputState(BaseModel):
    """面试分析的输入状态，包含原始记录文件COS ID。"""
    record_cos_id: Annotated[int, ...] = Field(default=0, description="原始记录文件COS ID")


class InterviewAnalysisOutputState(BaseModel):
    """面试分析的输出状态，包含生成的markdown文档。"""
    markdown_document: Annotated[str, ...] = Field(default="", description="生成的markdown文档")
