from typing import List, Dict, Any, NotRequired, Literal

from typing_extensions import TypedDict, Annotated

from ai.agents.base_agent import BaseState


class InterviewSentence(TypedDict):
    """一个面试句子，包含句子文本和句子类型。"""
    # 角色
    role: Annotated[str, ...]

    # 句子文本
    text: Annotated[str, ...]


class InterviewQA(TypedDict):
    """一个面试问题和对应的回答。"""
    # 问题ID
    id: Annotated[int, ...]

    # 问题类型
    type: Annotated[Literal["Personal", "Project", "Specialization"], ...]

    # 问题上下文
    context: Annotated[str, ...]

    # 问题摘要
    question_summary: Annotated[str, ...]

    # 候选人回答
    candidate_answer: Annotated[str, ...]


class EvaluationMetric(TypedDict):
    """单个评估指标。"""
    # 准确程度
    accuracy: Annotated[str, ...]

    # 完整程度
    completeness: Annotated[str, ...]


class InterviewQAEvaluate(TypedDict):
    """一个面试问题的建议回答，包含问题的详细信息。"""
    # 问题ID
    question_id: Annotated[int, ...]

    # 建议答案
    suggest_answer: Annotated[str, ...]


class InterviewAnalysisState(BaseState):
    # 1. 原始记录文件COS ID (input)
    record_cos_id: Annotated[int, ...]

    # 2. 原始转录文本
    taskid: Annotated[str, ...]
    raw_transcript: Annotated[str, ...]

    # 3.1. 是否要进行敏感信息处理
    with_sanitized: Annotated[bool, ...]
    # 3.2 敏感信息处理后的转录文本
    sanitized_transcript: Annotated[str, ...]

    # 4. 润色后的转录文本
    polished_transcript: Annotated[str, ...]

    # 5. 格式化后的转录文本
    formatted_transcript: Annotated[List[InterviewSentence], ...]

    # 6. 润色后的问答对
    polished_qa: Annotated[List[InterviewQA], ...]

    # 7. 答案评估结果列表
    answer_evaluations: Annotated[List[InterviewQAEvaluate], ...]

    # 8. 生成的markdown文档
    markdown_document: Annotated[str, ...]
