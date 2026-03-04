from utils.const import MINUTE_SEC

# state version
PAPER_TRANSLATE_STATE_VERSION = "1.0.0"

# node名称
PDF2MARKDOWN = "pdf2markdown"
MARKDOWN_PREPARATION = "markdown_preparation"
TRANSLATOR = "translator"
TRANSLATED_AGGREGATOR = "translated_aggregator"

# node LLM group
TRANSLATER_LLM_GROUP = "grok4-fast"

# 常量
URL_EXPIRE_SEC = 5 * MINUTE_SEC

# 文件命名
ARCHIVE_MARKDOWN_ZIP_FORMAT = "{request_id}-markdown_pack.zip"
RESULT_FORMAT = "{request_id}-result.md"

# prompt路径
TRANSLATOR_PROMPT = "paper_translate_agent/translator.md"