from typing import Any

from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from ai.agents.base_agent import BaseAgent
from ai.agents.transcribe_polish_agent.const import DOCUMENT_SPLITTER, TRANSCRIBE_POLISHER, \
    TRANSCRIBE_POLISHED_AGGREGATOR
from ai.agents.transcribe_polish_agent.nodes.document_splitter import document_splitter
from ai.agents.transcribe_polish_agent.nodes.transcribe_polished_aggregator import transcribe_polished_aggregator
from ai.agents.transcribe_polish_agent.nodes.transcribe_polisher import transcribe_polisher
from ai.agents.transcribe_polish_agent.conditions.paragraphs_polish_distributor import paragraphs_polish_distributor
from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import TranscribePolishState
from utils.utils import get_saver

class TranscribePolishAgent(BaseAgent):
    def name(self) -> str:
        return "transcribe_polish_agent"

    def build(self) -> CompiledStateGraph:
        # 构建工作流
        agent_builder = StateGraph(TranscribePolishState)

        # 添加节点
        agent_builder.add_node(DOCUMENT_SPLITTER, document_splitter)
        agent_builder.add_node(TRANSCRIBE_POLISHER, transcribe_polisher)
        agent_builder.add_node(TRANSCRIBE_POLISHED_AGGREGATOR, transcribe_polished_aggregator)

        # 添加边连接节点
        agent_builder.add_edge(START, DOCUMENT_SPLITTER)
        agent_builder.add_conditional_edges(
            DOCUMENT_SPLITTER,
            paragraphs_polish_distributor,
            [TRANSCRIBE_POLISHER]
        )
        agent_builder.add_edge(TRANSCRIBE_POLISHER, TRANSCRIBE_POLISHED_AGGREGATOR)
        agent_builder.add_edge(TRANSCRIBE_POLISHED_AGGREGATOR, END)

        # 创建检查点
        checkpointer = get_saver("mysql")

        # 编译代理
        agent = agent_builder.compile(
            checkpointer=checkpointer,
        )

        return agent

    def state_to_output(self, state: dict, config: dict = None) -> Any:
        raise NotImplementedError("TranscribePolishAgent state_to_output not implemented.")


