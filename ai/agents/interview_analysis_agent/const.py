from utils.const import MINUTE_SEC, SECOND_SEC

# 语音识别节点
SPEECH_RECOGNITION = "speech_recognition"
SENSITIVE_ELIMINATOR = "sensitive_eliminator"
TRANSCRIBE_POLISH_EXECUTOR = "transcribe_polish_executor"
TRANSCRIBE_FORMATTER = "transcribe_formatter"
QUESTION_EXTRACTOR = "question_extractor"
ANSWER_CHECKER = "answer_checker"
DOCUMENT_AGGREGATOR = "document_aggregator"

# 模型使用
SENSITIVE_ELIMINATOR_LLM_GROUP = "grok4-fast"
TRANSCRIBE_FORMATTER_LLM_GROUP = "gemini-2.5-flash"
QUESTION_EXTRACTOR_LLM_GROUP = "grok4-fast"
ANSWER_CHECKER_LLM_GROUP = "grok4-fast"

# 时间常量
URL_EXPIRE_SEC = 30 * MINUTE_SEC
POLLING_QUERY_INTERVAL_SEC = 30 * SECOND_SEC

# 命名规范
TRANSCRIPT_RAW_FILENAME = "{}-raw-transcript.txt"
TRANSCRIPT_POLISHED_FILENAME = "{}-polished-transcript.txt"
RESULT_FORMAT = "{requestid}-result.md"
