import operator
from typing import Annotated
from pydantic import BaseModel, Field


class Segment(BaseModel):
    """
    段落，包含每个段落的编号和具体内容。
    之后会被润色。
    """
    id: Annotated[int, ...] = Field(default=-1, description="段落 ID")
    text: Annotated[str, ...] = Field(default="", description="段落文本")


class ASROverallState(BaseModel):
    # 1. 原始 COS File ID, 音频或视频
    record_cos_id: Annotated[int, ...] = Field(default=-1, description="原始 COS File ID, 音频或视频")

    # 2. 原始转录文本
    taskid: Annotated[str | None, ...] = Field(default=None, description="任务 ID")
    raw_transcript: Annotated[str | None, ...] = Field(default=None, description="原始转录文本")

    # 3. 去除时间戳，切割后等待分别润色的文本段落
    before_segments: Annotated[list[Segment] | None, ...] = Field(default=None,
                                                                  description="去除时间戳，切割后等待分别润色的文本段落")

    # 4. 切割后分别润色完成的文本段落
    after_segments: Annotated[list[Segment] | None, operator.add] = Field(default_factory=list,
                                                                          description="切割后分别润色完成的文本段落")

    # 5. 组合完成的最终文本
    final_transcript: Annotated[str | None, ...] = Field(default=None, description="组合完成的最终文本")


class ASRInputState(BaseModel):
    record_cos_id: Annotated[int, ...] = Field(default=-1, description="原始 COS File ID, 音频或视频")


class ASROutputState(BaseModel):
    final_transcript: Annotated[str | None, ...] = Field(default=None, description="组合完成的最终文本")


class PolishWorkerState(BaseModel):
    # 1. 待润色的文本段落 (input)
    segment: Annotated[Segment, ...] = Field(default=None, description="待润色的文本段落 (input)")
