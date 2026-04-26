import logging
from typing import Any, cast

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.asr_agent.asr_agent import ASRAgent
from ai.agents.asr_agent.const import ASR_STATE_VERSION
from ai.agents.asr_agent.state.asr_state import ASRInputState
from ai.agents.base_agent import BaseContext, RunnableConfigConfigurable
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisOverallState
from utils.log.setup import LogHelper
from utils.misc.msic import get_uuid

logger = LogHelper.get_logger(__name__)


def transcribe_executor(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
     执行ASR模型的转录任务。

    Args:
        state: InterviewAnalysisOverallState, 包含输入的原始记录文件COS ID和转录文本。
        runtime: Runtime[BaseContext], 任务上下文

    Returns:
        Command, 包含执行的命令和参数。

    """
    logger.info(f"开始执行ASR模型，记录文件COS ID: {state.record_cos_id}", extra=runtime.context.model_dump())
    asr_agent = ASRAgent()

    asr_request_id = get_uuid()
    asr_state = ASRInputState(
        record_cos_id=state.record_cos_id,
    )
    asr_context = BaseContext(
        root=runtime.context.root,
        parent=runtime.context.request_id,
        request_id=asr_request_id,
        user_id=runtime.context.user_id,
        ai_name=asr_agent.name(),
        state_version=ASR_STATE_VERSION,
    )
    asr_configurable = RunnableConfigConfigurable(
        thread_id=asr_request_id,
    )
    asr_config = RunnableConfig(
        configurable=cast(dict[str, Any], asr_configurable),
    )
    logger.info(f"ASR模型准备执行，请求ID: {asr_request_id}", extra=runtime.context.model_dump())
    output_asr_state, asr_context, asr_config, asr_configurable = asr_agent.invoke(asr_state, asr_context, asr_config,
                                                                                   asr_configurable,
                                                                                   raise_exceptions=True)
    logger.info(f"ASR模型执行完成，请求ID: {asr_request_id}", extra=runtime.context.model_dump())
    return Command(
        update={
            "transcript": output_asr_state.final_transcript
        }
    )
