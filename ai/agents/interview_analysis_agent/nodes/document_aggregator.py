from langchain_openai import ChatOpenAI
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState, InterviewQA, InterviewQAEvaluate
from utils.helpers.local_storage_helper import LocalStorageHelper


def generate_markdown_document(polished_qa: list[InterviewQA], answer_evaluations: list[InterviewQAEvaluate]) -> str:
    """
    将问答对和答案评估匹配并生成markdown格式的文档
    
    Args:
        polished_qa: 润色后的问答对列表
        answer_evaluations: 答案评估结果列表
        
    Returns:
        str: markdown格式的文档
    """
    # 创建问题ID到评估结果的映射
    evaluation_map = {eval_item["question_id"]: eval_item for eval_item in answer_evaluations}
    
    markdown_lines = []
    markdown_lines.append("# 面试问答分析报告")
    markdown_lines.append("")
    
    # 遍历问答对，根据ID匹配评估结果
    for qa_item in polished_qa:
        question_id = qa_item["id"]
        question_summary = qa_item["question_summary"]

        # 获取对应的评估结果
        evaluation = evaluation_map.get(question_id)
        suggest_answer = evaluation["suggest_answer"] if evaluation else ""
        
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
    
    return "\n".join(markdown_lines)


def document_aggregator(state: InterviewAnalysisState) -> Command:
    """
    文档聚合节点，将polished_qa和answer_evaluation进行匹配，输出为markdown格式
    """
    requestid = state['_global_request_id']
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "document_aggregator start.")
    
    # 获取数据
    polished_qa = state.get("polished_qa", [])
    answer_evaluations = state.get("answer_evaluations", [])
    
    # 生成markdown文档
    markdown_document = generate_markdown_document(polished_qa, answer_evaluations)
    
    local_helper.log(requestid, "document_aggregator end.")
    return Command(
        update={
            "markdown_document": markdown_document
        }
    )