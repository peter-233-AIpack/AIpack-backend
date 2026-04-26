import logging
import re

from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.asr_agent.const import MAX_SEGMENT_LENGTH
from ai.agents.asr_agent.state.asr_state import ASROverallState, Segment
from ai.agents.base_agent import BaseContext
from utils.log.setup import LogHelper

logger = LogHelper.get_logger(__name__)

def clean_and_split(state: ASROverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    去除时间戳，切割后等待分别润色的文本段落
    Args:
        state: ASROverallState
    """
    logger.info("clean_and_split开始", extra=runtime.context.model_dump())
    raw_transcript = state.raw_transcript

    # 去除时间戳
    pattern = r"\[\d+:\d+\.\d+,\d+:\d+\.\d+\]"
    cleaned_transcript = re.sub(pattern, "", raw_transcript)

    # 切分段落
    segments = cleaned_transcript.split("\n")
    segments = [segment.strip() for segment in segments if segment.strip()]

    # 合并段落，最大长度MAX_SEGMENT_LENGTH字符
    merged_segments: list[str] = list()
    current_segment = ""
    for segment in segments:
        if len(current_segment) + len(segment) > MAX_SEGMENT_LENGTH:
            merged_segments.append(current_segment)
            current_segment = segment
        else:
            current_segment += segment
    if current_segment:
        merged_segments.append(current_segment)

    # 转换为段落格式
    final_segments = [Segment(id=i, text=segment) for i, segment in enumerate(merged_segments)]

    logger.info("clean_and_split结束", extra=runtime.context.model_dump())
    # 更新状态
    return Command(
        update={
            "before_segments": final_segments
        }
    )
