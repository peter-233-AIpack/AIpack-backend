from typing import Any, Literal, override
from langchain_core.runnables import RunnableConfig
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph
from ai.agents.base_agent import BaseAgent, BaseContext, RunnableConfigConfigurable
from ai.agents.paper_translate_agent.const import PDF2MARKDOWN, TRANSLATOR, TRANSLATED_AGGREGATOR, MARKDOWN_PREPARATION, \
    RESULT_FORMAT, CHECKPOINT_SAVER_TYPE, LOCAL_STORAGE_HELPER_TYPE
from ai.agents.paper_translate_agent.nodes.markdown_preparation import markdown_preparation
from ai.agents.paper_translate_agent.nodes.pdf2markdown import pdf2markdown
from ai.agents.paper_translate_agent.nodes.translated_aggregator import translated_aggregator
from ai.agents.paper_translate_agent.conditions.paragraphs_translate_distributor import paragraphs_translate_distributor
from ai.agents.paper_translate_agent.nodes.translator import translator
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState, \
    PaperTranslateOutputState, PaperTranslateInputState
from utils.checkpoint_saver.cs_provider import CheckpointSaverProvider
from utils.local_storage.base_local_storage_helper import LocalStorageType
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.const import OverallStateT, InputStateT, OutputStateT
from utils.misc.msic import get_uuid


class PaperTranslateAgent(BaseAgent):
    @override
    def name(self) -> str:
        return "paper_translate_agent"

    @override
    def build(self) -> CompiledStateGraph:
        # 构建工作流
        agent_builder = StateGraph(PaperTranslateOverallState)

        # 添加节点
        agent_builder.add_node(PDF2MARKDOWN, pdf2markdown)
        agent_builder.add_node(MARKDOWN_PREPARATION, markdown_preparation)
        agent_builder.add_node(TRANSLATOR, translator)
        agent_builder.add_node(TRANSLATED_AGGREGATOR, translated_aggregator)

        # 添加边连接节点
        agent_builder.add_edge(START, PDF2MARKDOWN)
        agent_builder.add_edge(PDF2MARKDOWN, MARKDOWN_PREPARATION)
        agent_builder.add_conditional_edges(
            MARKDOWN_PREPARATION,
            paragraphs_translate_distributor,
            [TRANSLATOR]
        )
        agent_builder.add_edge(TRANSLATOR, TRANSLATED_AGGREGATOR)
        agent_builder.add_edge(TRANSLATED_AGGREGATOR, END)

        checkpointer = CheckpointSaverProvider.get_saver(CHECKPOINT_SAVER_TYPE)
        agent = agent_builder.compile(
            checkpointer=checkpointer,
        )

        return agent

    @override
    def _state_to_output(self, state: PaperTranslateOutputState, context: BaseContext, config: RunnableConfig,
                         configurable: RunnableConfigConfigurable) -> dict[str, str]:
        request_id = context.request_id
        local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)

        filename = f"{get_uuid()}.tmp"
        filekey = RESULT_FORMAT.format(requestid=request_id)
        translated_text = state.translated_text

        local_helper.store(LocalStorageType.TMP, filename, translated_text)

        return {filekey: filename}

    @override
    def _dict_to_schema(self, state_dict: dict[str, Any], state_type: Literal[
        'overall', 'input', 'output'
    ]) -> OverallStateT | InputStateT | OutputStateT:
        if state_type == 'overall':
            return PaperTranslateOverallState(**state_dict)
        elif state_type == 'input':
            return PaperTranslateInputState(**state_dict)
        elif state_type == 'output':
            return PaperTranslateOutputState(**state_dict)
        else:
            raise ValueError(f"Unknown state type: {state_type}")
