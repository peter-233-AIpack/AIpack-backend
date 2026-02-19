import logging
from typing import List

from langgraph.types import Send
from loguru import logger

from ai.agents.paper_translate_agent.const import TRANSLATER
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateState
from utils.helpers.local_storage_helper import LocalStorageHelper


def paragraphs_translate_distributor(state: PaperTranslateState) -> List[Send]:
    """
    段落翻译分发器，将markdown_content分割为多个段落，并发送给TRANSLATER节点处理
    
    Args:
        state: 论文翻译状态
        
    Returns:
        List[Send]: 发送给TRANSLATER节点的任务列表
    """
    requestid = state.get("_global_request_id")
    userid = state.get("_global_user_id")
    ainame = state.get("_global_ai_name")

    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "paragraph translate distributor start.")
    
    # 获取markdown_content
    markdown_content = state.get("markdown_content")
    if not markdown_content:
        local_helper.log(requestid, "markdown_content is required", logging.ERROR)
        local_helper.log(requestid, "paragraph translate distributor end with error.")
        return []
    
    # 按空行分割段落
    raw_paragraphs = markdown_content.split('\n\n')
    local_helper.log(requestid, f"paragraph translate distributor, raw_paragraphs count: {len(raw_paragraphs)}")
    
    # 合并段落，使每段字符数小于MAX_TOKENS
    merged_paragraphs = []
    current_chunk = ""
    
    MAX_TOKENS = 5000
    for paragraph in raw_paragraphs:
        # 如果当前段落本身已经超过MAX_TOKENS字符，则单独处理
        if len(paragraph) > MAX_TOKENS:
            # 如果有累积的chunk，先添加
            if current_chunk.strip():
                merged_paragraphs.append(current_chunk.strip())
                current_chunk = ""
            # 将超长段落单独添加
            merged_paragraphs.append(paragraph)
        else:
            # 检查添加当前段落后是否会超过MAX_TOKENS字符
            if len(current_chunk) + len(paragraph) + 2 <= MAX_TOKENS:  # +2 for \n\n
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
            else:
                # 保存当前chunk，开始新的chunk
                if current_chunk.strip():
                    merged_paragraphs.append(current_chunk.strip())
                current_chunk = paragraph 
    
    # 添加最后一个chunk
    if current_chunk.strip():
        merged_paragraphs.append(current_chunk.strip())
    
    local_helper.log(requestid, f"paragraph translate distributor, merged_paragraphs count: {len(merged_paragraphs)}")

    local_helper.log(requestid, "paragraph translate distributor end.")
    
    # 为每个段落创建Send任务
    return [Send(
        node=TRANSLATER,
        arg={
            "_global_request_id": requestid,
            "_global_user_id": userid,
            "_global_ai_name": ainame,
            "paragraph": {
                "id": idx,
                "content": paragraph
            }
        }
    ) for idx, paragraph in enumerate(merged_paragraphs)]
