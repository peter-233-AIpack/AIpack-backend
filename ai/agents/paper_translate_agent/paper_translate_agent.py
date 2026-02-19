from typing import Any

from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from ai.agents.base_agent import BaseAgent
from ai.agents.paper_translate_agent.const import PDF2MARKDOWN, TRANSLATER, TRANSLATED_AGGREGATOR, MARKDOWN_PREPARATION, \
    RESULT_FORMAT
from ai.agents.paper_translate_agent.nodes.markdown_preparation import markdown_preparation
from ai.agents.paper_translate_agent.nodes.pdf2markdown import pdf2markdown
from ai.agents.paper_translate_agent.nodes.translater import translater
from ai.agents.paper_translate_agent.nodes.translated_aggregator import translated_aggregator
from ai.agents.paper_translate_agent.conditions.paragraphs_translate_distributor import paragraphs_translate_distributor
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateState
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import get_saver, get_uuid


class PaperTranslateAgent(BaseAgent):
    def name(self) -> str:
        return "paper_translate_agent"

    def build(self) -> CompiledStateGraph:
        # 构建工作流
        agent_builder = StateGraph(PaperTranslateState)

        # 添加节点
        agent_builder.add_node(PDF2MARKDOWN, pdf2markdown)
        agent_builder.add_node(MARKDOWN_PREPARATION, markdown_preparation)
        agent_builder.add_node(TRANSLATER, translater)
        agent_builder.add_node(TRANSLATED_AGGREGATOR, translated_aggregator)

        # 添加边连接节点
        agent_builder.add_edge(START, PDF2MARKDOWN)
        agent_builder.add_edge(PDF2MARKDOWN, MARKDOWN_PREPARATION)
        agent_builder.add_conditional_edges(
            MARKDOWN_PREPARATION,
            paragraphs_translate_distributor,
            [TRANSLATER]
        )
        agent_builder.add_edge(TRANSLATER, TRANSLATED_AGGREGATOR)
        agent_builder.add_edge(TRANSLATED_AGGREGATOR, END)

        checkpointer = get_saver("mysql")
        agent = agent_builder.compile(
            checkpointer=checkpointer,
        )

        return agent

    def state_to_output(self, state: dict, config: dict = None) -> dict[str, str]:
        requestid = state['_global_request_id']
        local_helper = LocalStorageHelper()

        filename = f"{get_uuid()}.tmp"
        filekey = RESULT_FORMAT.format(requestid=requestid)
        translated_text = state['translated_text']

        local_helper.store(LocalStorageType.TMP, filename, translated_text, True)

        return {filekey: filename}
