from typing import override, Any, Literal

from langchain_core.runnables import RunnableConfig
from langgraph.constants import START, END
from langgraph.graph.state import CompiledStateGraph, StateGraph

from ai.agents.asr_agent.conditions.assign_polish_workers import assign_polish_workers
from ai.agents.asr_agent.const import TRANSCRIBE, CLEAN_AND_SPLIT, POLISHER, POLISH_AGGREGATOR, RESULT_FILENAME
from ai.agents.asr_agent.nodes.clean_and_split import clean_and_split
from ai.agents.asr_agent.nodes.polish_aggregator import polish_aggregator
from ai.agents.asr_agent.nodes.polisher import polisher
from ai.agents.asr_agent.nodes.transcribe import transcribe
from ai.agents.asr_agent.state.asr_state import ASROverallState, ASRInputState, ASROutputState
from ai.agents.base_agent import BaseAgent, BaseContext, RunnableConfigConfigurable
from utils.const import OverallStateT, InputStateT, OutputStateT
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import get_saver, get_uuid


class ASRAgent(BaseAgent[ASROverallState, ASRInputState, ASROutputState]):
    @override
    def name(self) -> str:
        return "asr_agent"

    @override
    def build(self) -> CompiledStateGraph[OverallStateT, BaseContext, InputStateT, OutputStateT]:
        agent_builder = StateGraph(
            state_schema=ASROverallState,
            context_schema=BaseContext,
            input_schema=ASRInputState,
            output_schema=ASROutputState,
        )

        agent_builder.add_node(TRANSCRIBE, transcribe)
        agent_builder.add_node(CLEAN_AND_SPLIT, clean_and_split)
        agent_builder.add_node(POLISHER, polisher)
        agent_builder.add_node(POLISH_AGGREGATOR, polish_aggregator)

        agent_builder.add_edge(START, TRANSCRIBE)
        agent_builder.add_edge(TRANSCRIBE, CLEAN_AND_SPLIT)
        agent_builder.add_conditional_edges(
            CLEAN_AND_SPLIT, assign_polish_workers, [POLISHER]
        )
        agent_builder.add_edge(POLISHER, POLISH_AGGREGATOR)
        agent_builder.add_edge(POLISH_AGGREGATOR, END)

        checkpointer = get_saver("mysql")
        agent = agent_builder.compile(
            checkpointer=checkpointer
        )

        return agent

    @override
    def _state_to_output(self, state: ASROutputState, context: BaseContext, config: RunnableConfig,
                         configurable: RunnableConfigConfigurable) -> dict[str, str]:
        transcript_doc = state.final_transcript
        local_helper = LocalStorageHelper()

        # 保存数据到临时存储
        local_filename = f"{get_uuid()}.tmp"
        cos_filename = RESULT_FILENAME.format(request_id=context.request_id)
        local_helper.store(LocalStorageType.TMP, local_filename, data=transcript_doc)

        # 输出结果
        output_dict = {
            cos_filename: local_filename
        }
        return output_dict

    @override
    def _dict_to_schema(self, state_dict: dict[str, Any], state_type: Literal[
        'overall', 'input', 'output'
    ]) -> OverallStateT | InputStateT | OutputStateT:
        if state_type == 'overall':
            return ASROverallState(**state_dict)
        elif state_type == 'input':
            return ASRInputState(**state_dict)
        elif state_type == 'output':
            return ASROutputState(**state_dict)
        else:
            raise ValueError(f"Unknown state type: {state_type}")
