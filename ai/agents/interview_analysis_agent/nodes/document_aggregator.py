import logging
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisOverallState
from utils.log.setup import LogHelper

logger = LogHelper.get_logger(__name__)


def document_aggregator(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    文档聚合节点，将polished_qa和answer_evaluation进行匹配，输出为markdown格式
    """
    # 获取数据

    logger.info(f"开始文档聚合，问答数量: {len(state.extracted_qa)}，评估数量: {len(state.answer_evaluations)}",
                extra=runtime.context.model_dump())

    extracted_qa = state.extracted_qa
    answer_evaluations = state.answer_evaluations

    # 生成markdown文档
    evaluation_map = {eval_item.question_id: eval_item for eval_item in answer_evaluations}

    markdown_lines = []
    markdown_lines.append("# 面试问答分析报告")
    markdown_lines.append("")

    # 遍历问答对，根据ID匹配评估结果
    for qa_item in extracted_qa:
        question_id = qa_item.id
        question_summary = qa_item.question_summary

        # 获取对应的评估结果
        evaluation = evaluation_map.get(question_id)
        suggest_answer = evaluation.suggest_answer if evaluation else ""

        # 生成markdown内容
        markdown_lines.append(f"# {question_summary}")
        markdown_lines.append("")

        if suggest_answer:
            markdown_lines.append("## 建议答案")
            markdown_lines.append("")
            markdown_lines.append(suggest_answer)
            markdown_lines.append("")

        markdown_lines.append("---")
        markdown_lines.append("")

    markdown_document = "\n".join(markdown_lines)

    logger.info(f"文档聚合完成", extra=runtime.context.model_dump())

    return Command(
        update={
            "markdown_document": markdown_document
        }
    )
