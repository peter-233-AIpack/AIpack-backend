from utils.misc.const import MINUTE_SEC, SECOND_SEC

# state version
ASR_STATE_VERSION = "1.0.0"

# node名称
TRANSCRIBE = "transcribe"
CLEAN_AND_SPLIT = "clean_and_split"
ASSIGN_POLISH_WORKERS = "assign_polish_workers"
POLISHER = "polisher"
POLISH_AGGREGATOR = "polish_aggregator"

# node LLM group
TRANSCRIBE_POLISH_LLM_GROUP = "grok4-fast"

# 常量
URL_EXPIRE_SEC = 30 * MINUTE_SEC
POLLING_QUERY_INTERVAL_SEC = 30 * SECOND_SEC
MAX_SEGMENT_LENGTH = 3000

# 文件命名
TRANSCRIPT_RAW_FILENAME = "{request_id}-raw-transcript.txt"
RESULT_FILENAME = "{request_id}-result.txt"

# prompt路径
TRANSCRIBE_POLISH_PROMPT_PATH = "asr_agent/transcribe_polish.md"

# utils组常量
CHECKPOINT_SAVER_TYPE = "mysql"
LOCAL_STORAGE_HELPER_TYPE = "v1"
DB_STORAGE_HELPER_TYPE = "mysql"
COS_STORAGE_HELPER_TYPE = "tencent"
ASR_HELPER_TYPE = "tencent"
