from typing import Any

from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from ai.agents.base_agent import BaseAgent
from ai.agents.interview_analysis_agent.const import SPEECH_RECOGNITION, SENSITIVE_ELIMINATOR, \
    TRANSCRIBE_POLISH_EXECUTOR, TRANSCRIBE_FORMATTER, QUESTION_EXTRACTOR, ANSWER_CHECKER, DOCUMENT_AGGREGATOR
from ai.agents.interview_analysis_agent.nodes.answer_checker import answer_checker
from ai.agents.interview_analysis_agent.nodes.document_aggregator import document_aggregator
from ai.agents.interview_analysis_agent.nodes.question_extractor import question_extractor
from ai.agents.interview_analysis_agent.nodes.sensitive_eliminator import sensitive_eliminator
from ai.agents.interview_analysis_agent.nodes.speech_recognition import speech_recognition
from ai.agents.interview_analysis_agent.nodes.transcribe_formatter import transcribe_formatter
from ai.agents.interview_analysis_agent.nodes.transcribe_polish_executor import transcribe_polish_executor
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState
from ai.agents.paper_translate_agent.const import RESULT_FORMAT
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import get_saver, get_uuid


class InterviewAnalysisAgent(BaseAgent):

    def name(self) -> str:
        return "interview_analysis_agent"

    def build(self) -> CompiledStateGraph:
        # 构建工作流
        agent_builder = StateGraph(InterviewAnalysisState)

        # 添加节点
        agent_builder.add_node(SPEECH_RECOGNITION, speech_recognition)
        agent_builder.add_node(SENSITIVE_ELIMINATOR, sensitive_eliminator)
        agent_builder.add_node(TRANSCRIBE_POLISH_EXECUTOR, transcribe_polish_executor)
        agent_builder.add_node(TRANSCRIBE_FORMATTER, transcribe_formatter)
        agent_builder.add_node(QUESTION_EXTRACTOR, question_extractor)
        agent_builder.add_node(ANSWER_CHECKER, answer_checker)
        agent_builder.add_node(DOCUMENT_AGGREGATOR, document_aggregator)

        # 添加边连接节点
        agent_builder.add_edge(START, SPEECH_RECOGNITION)
        agent_builder.add_edge(SPEECH_RECOGNITION, SENSITIVE_ELIMINATOR)
        agent_builder.add_edge(SENSITIVE_ELIMINATOR, TRANSCRIBE_POLISH_EXECUTOR)
        agent_builder.add_edge(TRANSCRIBE_POLISH_EXECUTOR, TRANSCRIBE_FORMATTER)
        agent_builder.add_edge(TRANSCRIBE_FORMATTER, QUESTION_EXTRACTOR)
        agent_builder.add_edge(QUESTION_EXTRACTOR, ANSWER_CHECKER)
        agent_builder.add_edge(ANSWER_CHECKER, DOCUMENT_AGGREGATOR)
        agent_builder.add_edge(DOCUMENT_AGGREGATOR, END)

        # 创建检查点
        checkpointer = get_saver("mysql")

        # 编译代理
        agent = agent_builder.compile(
            checkpointer=checkpointer,
        )

        return agent

    def state_to_output(self, state: dict, config: dict = None) -> dict[str, str]:
        markdown_content = state['markdown_document']
        local_helper = LocalStorageHelper()

        cos_filename = RESULT_FORMAT.format(requestid=state['_global_request_id'])
        tmp_filename = f"{get_uuid()}.tmp"

        local_helper.store(LocalStorageType.TMP, tmp_filename, markdown_content, True)

        return {cos_filename: tmp_filename}
