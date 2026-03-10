from typing import Any, Literal, override
from langchain_core.runnables import RunnableConfig
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph
from ai.agents.base_agent import BaseAgent, BaseContext, RunnableConfigConfigurable
from ai.agents.interview_analysis_agent.const import TRANSCRIBE_EXECUTOR, TRANSCRIBE_FORMATTER, QUESTION_EXTRACTOR, \
    ANSWER_EVALUATOR, DOCUMENT_AGGREGATOR, DB_STORAGE_HELPER_TYPE, LOCAL_STORAGE_HELPER_TYPE, CHECKPOINT_SAVER_TYPE
from ai.agents.interview_analysis_agent.nodes.answer_evaluator import answer_evaluator
from ai.agents.interview_analysis_agent.nodes.document_aggregator import document_aggregator
from ai.agents.interview_analysis_agent.nodes.question_extractor import question_extractor
from ai.agents.interview_analysis_agent.nodes.transcribe_executor import transcribe_executor
from ai.agents.interview_analysis_agent.nodes.transcribe_formatter import transcribe_formatter
from ai.agents.interview_analysis_agent.states.interview_analysis_state import \
    InterviewAnalysisOverallState, InterviewAnalysisInputState, InterviewAnalysisOutputState
from ai.agents.paper_translate_agent.const import RESULT_FORMAT
from utils.checkpoint_saver.cs_provider import CheckpointSaverProvider
from utils.local_storage.base_local_storage_helper import LocalStorageType
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.const import OverallStateT, InputStateT, OutputStateT
from utils.misc.msic import get_uuid


class InterviewAnalysisAgent(
    BaseAgent[InterviewAnalysisOverallState, InterviewAnalysisInputState, InterviewAnalysisOutputState]
):
    @override
    def name(self) -> str:
        return "interview_analysis_agent"

    @override
    def build(self) -> CompiledStateGraph:
        # 构建工作流
        agent_builder = StateGraph(
            state_schema=InterviewAnalysisOverallState,
            context_schema=BaseContext,
            input_schema=InterviewAnalysisInputState,
            output_schema=InterviewAnalysisOutputState,
        )

        # 添加节点
        agent_builder.add_node(TRANSCRIBE_EXECUTOR, transcribe_executor)
        agent_builder.add_node(TRANSCRIBE_FORMATTER, transcribe_formatter)
        agent_builder.add_node(QUESTION_EXTRACTOR, question_extractor)
        agent_builder.add_node(ANSWER_EVALUATOR, answer_evaluator)
        agent_builder.add_node(DOCUMENT_AGGREGATOR, document_aggregator)

        # 添加边连接节点
        agent_builder.add_edge(START, TRANSCRIBE_EXECUTOR)
        agent_builder.add_edge(TRANSCRIBE_EXECUTOR, TRANSCRIBE_FORMATTER)
        agent_builder.add_edge(TRANSCRIBE_FORMATTER, QUESTION_EXTRACTOR)
        agent_builder.add_edge(QUESTION_EXTRACTOR, ANSWER_EVALUATOR)
        agent_builder.add_edge(ANSWER_EVALUATOR, DOCUMENT_AGGREGATOR)
        agent_builder.add_edge(DOCUMENT_AGGREGATOR, END)

        # 创建检查点
        checkpointer = CheckpointSaverProvider.get_saver(CHECKPOINT_SAVER_TYPE)

        # 编译代理
        agent = agent_builder.compile(
            checkpointer=checkpointer,
        )
        return agent

    @override
    def _state_to_output(self, state: InterviewAnalysisOutputState, context: BaseContext, config: RunnableConfig,
                         configurable: RunnableConfigConfigurable) -> dict[str, str]:
        markdown_content = state.markdown_document
        local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)

        cos_filename = RESULT_FORMAT.format(requestid=context.request_id)
        tmp_filename = f"{get_uuid()}.tmp"

        local_helper.store(LocalStorageType.TMP, tmp_filename, markdown_content)
        return {cos_filename: tmp_filename}

    @override
    def _dict_to_schema(self, state_dict: dict[str, Any], state_type: Literal[
        'overall', 'input', 'output'
    ]) -> OverallStateT | InputStateT | OutputStateT:
        if state_type == 'overall':
            return InterviewAnalysisOverallState(**state_dict)
        elif state_type == 'input':
            return InterviewAnalysisInputState(**state_dict)
        elif state_type == 'output':
            return InterviewAnalysisOutputState(**state_dict)
        else:
            raise ValueError(f"Unknown state type: {state_type}")
