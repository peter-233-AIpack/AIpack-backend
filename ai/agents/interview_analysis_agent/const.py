from utils.misc.const import MINUTE_SEC, SECOND_SEC

# state version
INTERVIEW_ANALYSIS_STATE_VERSION = "1.0.0"

# node名称
ANSWER_EVALUATOR = "answer_evaluator"
DOCUMENT_AGGREGATOR = "document_aggregator"
QUESTION_EXTRACTOR = "question_extractor"
TRANSCRIBE_EXECUTOR = "transcribe_executor"
TRANSCRIBE_FORMATTER = "transcribe_formatter"

# node LLM group
TRANSCRIBE_FORMATTER_LLM_GROUP = "gemini-2.5-flash"
QUESTION_EXTRACTOR_LLM_GROUP = "gemini-2.5-flash"
ANSWER_EVALUATOR_LLM_GROUP = "grok4-fast"

# 常量
URL_EXPIRE_SEC = 30 * MINUTE_SEC
POLLING_QUERY_INTERVAL_SEC = 30 * SECOND_SEC

# 文件命名
TRANSCRIPT_RAW_FILENAME = "{}-raw-transcript.txt"
TRANSCRIPT_POLISHED_FILENAME = "{}-polished-transcript.txt"
RESULT_FORMAT = "{requestid}-result.md"

# prompt路径
TRANSCRIBE_FORMATTER_PROMPT = "interview_analysis_agent/transcribe_format.md"
QUESTION_EXTRACTOR_PROMPT = "interview_analysis_agent/question_extract.md"
ANSWER_EVALUATOR_PROMPT = "interview_analysis_agent/answer_evaluator.md"

# utils组常量
LOCAL_STORAGE_HELPER_TYPE = "v1"
DB_STORAGE_HELPER_TYPE = "mysql"
CHECKPOINT_SAVER_TYPE = "mysql"
