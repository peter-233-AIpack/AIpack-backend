# AIpack Backend 接口清单

本仓库基于 FastAPI 构建，共包含 **21** 个 HTTP 接口，按模块梳理如下：

## 1. 基础模块 (`server/main.py`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `GET` | `/api` | `root` | 返回服务欢迎信息，用于基础连通性检查。 |

## 2. 认证模块 (`server/app/routers/auth.py`，前缀 `/api/auth`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | `register` | 校验邀请码和邮箱唯一性后，创建新用户账号。 |
| `POST` | `/api/auth/login` | `login` | 校验用户邮箱和密码后，签发并返回 JWT Bearer 访问令牌。 |

## 3. 文件管理模块 (`server/app/routers/files.py`，前缀 `/api/files`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `GET` | `/api/files/upload/permission` | `get_upload_permission` | 校验文件名与大小后，为当前用户签发腾讯云 COS 临时上传凭证并创建上传记录。 |
| `GET` | `/api/files/private` | `list_private` | 按创建时间倒序查询当前用户未删除的私有文件列表。 |
| `GET` | `/api/files/public` | `list_public` | 按创建时间倒序查询当前用户未删除的公开文件列表。 |
| `DELETE` | `/api/files/private/{file_id}` | `delete_private` | 校验归属权限后，删除当前用户指定的私有文件。 |
| `DELETE` | `/api/files/public/{file_id}` | `delete_public` | 校验归属权限后，删除当前用户指定的公开文件。 |

## 4. AI Agent 模块 (`server/app/routers/files.py`，前缀 `/api/agents`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `POST` | `/api/agents/interview-analysis` | `run_interview_analysis` | 在后台异步启动面试分析 Agent 任务，并返回对应的任务请求 ID。 |
| `POST` | `/api/agents/paper-translate` | `run_paper_translate` | 在后台异步启动论文翻译 Agent 任务，并返回对应的任务请求 ID。 |
| `GET` | `/api/agents/archives` | `list_archives` | 按创建时间倒序查询当前用户在指定 `request_id` 下生成的中间归档文件列表。 |
| `GET` | `/api/agents/results` | `list_results` | 按创建时间倒序查询当前用户在指定 `request_id` 下生成的最终结果文件列表。 |

## 5. 任务请求模块 (`server/app/routers/files.py`，前缀 `/api/requests`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `GET` | `/api/requests/` | `list_requests` | 按创建时间倒序查询当前用户未删除的根级任务请求记录列表。 |

## 6. 文件下载模块 (`server/app/routers/files.py`，前缀 `/api/downloads`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `GET` | `/api/downloads/archives/{archive_id}` | `download_archive_info` | 校验归属权限后，生成并返回指定中间归档文件的临时 COS 预签名下载链接。 |
| `GET` | `/api/downloads/results/{result_id}` | `download_result_info` | 校验归属权限后，生成并返回指定最终结果文件的临时 COS 预签名下载链接。 |
| `GET` | `/api/downloads/private/{file_id}` | `download_private_info` | 校验归属权限后，生成并返回指定私有文件的临时 COS 预签名下载链接。 |
| `GET` | `/api/downloads/public/{file_id}` | `download_public_info` | 校验归属权限后，生成并返回指定公开文件的临时 COS 预签名下载链接。 |

## 7. 回调模块 (`server/app/routers/files.py`，前缀 `/api/callback`)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `POST` | `/api/callback/cos-status` | `cos_status` | 接收并验签腾讯云 COS 上传回调通知，更新上传状态并在数据库中创建对应的文件记录。 |

## 8. 文档模块 (`server/app/routers/docs.py`，无前缀)

| 方法 | 路径 | 处理函数 | 主要功能 |
| --- | --- | --- | --- |
| `GET` | `/openapi.json` | `get_openapi_endpoint` | 仅限管理员访问，返回 FastAPI 生成的 OpenAPI Schema JSON。 |
| `GET` | `/docs` | `get_docs` | 仅限管理员访问，返回 Swagger UI 接口文档页面。 |
| `GET` | `/redoc` | `get_redoc` | 仅限管理员访问，返回 ReDoc 接口文档页面。 |

---

# 删除 AI 相关模块（AI Agent 模块）可删除文件清单

以下清单基于当前仓库的模块依赖关系梳理，列出在移除 AI Agent 模块后**可直接删除的文件与目录**，以及**需同步清理引用的关联文件**。

## 一、可直接删除的目录与文件（共 55 个文件）

### 1. AI Agent 核心实现：`ai/`（整个目录，25 个文件）
- `ai/agents/base_agent.py`
- `ai/agents/asr_agent/asr_agent.py`
- `ai/agents/asr_agent/const.py`
- `ai/agents/asr_agent/conditions/assign_polish_workers.py`
- `ai/agents/asr_agent/nodes/clean_and_split.py`
- `ai/agents/asr_agent/nodes/polisher.py`
- `ai/agents/asr_agent/nodes/polish_aggregator.py`
- `ai/agents/asr_agent/nodes/transcribe.py`
- `ai/agents/asr_agent/state/asr_state.py`
- `ai/agents/interview_analysis_agent/const.py`
- `ai/agents/interview_analysis_agent/interview_analysis_agent.py`
- `ai/agents/interview_analysis_agent/nodes/answer_evaluator.py`
- `ai/agents/interview_analysis_agent/nodes/document_aggregator.py`
- `ai/agents/interview_analysis_agent/nodes/question_extractor.py`
- `ai/agents/interview_analysis_agent/nodes/transcribe_executor.py`
- `ai/agents/interview_analysis_agent/nodes/transcribe_formatter.py`
- `ai/agents/interview_analysis_agent/states/interview_analysis_state.py`
- `ai/agents/paper_translate_agent/const.py`
- `ai/agents/paper_translate_agent/paper_translate_agent.py`
- `ai/agents/paper_translate_agent/conditions/paragraphs_translate_distributor.py`
- `ai/agents/paper_translate_agent/nodes/markdown_preparation.py`
- `ai/agents/paper_translate_agent/nodes/pdf2markdown.py`
- `ai/agents/paper_translate_agent/nodes/translated_aggregator.py`
- `ai/agents/paper_translate_agent/nodes/translator.py`
- `ai/agents/paper_translate_agent/states/paper_translate_state.py`

### 2. AI Prompt 模板：`resources/prompt/`（整个目录，5 个文件）
- `resources/prompt/asr_agent/transcribe_polish.md`
- `resources/prompt/interview_analysis_agent/answer_evaluator.md`
- `resources/prompt/interview_analysis_agent/question_extract.md`
- `resources/prompt/interview_analysis_agent/transcribe_format.md`
- `resources/prompt/paper_translate_agent/translator.md`

### 3. LLM 调用工具：`utils/llm/`（整个目录，6 个文件，仅 AI Agent 使用）
- `utils/llm/base_llm_builder.py`
- `utils/llm/deepseek32special_llm_builder.py`
- `utils/llm/gemini25flash_llm_builder.py`
- `utils/llm/grok4fast_llm_builder.py`
- `utils/llm/llm_provider.py`
- `utils/llm/test_mode_llm_builder.py`

### 4. 语音识别（ASR）工具：`utils/asr/`（整个目录，5 个文件，仅 `asr_agent` 使用）
- `utils/asr/asr_helper_provider.py`
- `utils/asr/base_asr_helper.py`
- `utils/asr/tencent_asr_helper.py`
- `utils/asr/tencent_dynamic_asr_helper.py`
- `utils/asr/test_mode_asr_helper.py`

### 5. PDF 转换工具：`utils/pdf_converter/`（整个目录，5 个文件，仅 `paper_translate_agent` 使用）
- `utils/pdf_converter/base_pdf_converter.py`
- `utils/pdf_converter/pdf_converter_provider.py`
- `utils/pdf_converter/tencent_dynamic_pdf_converter.py`
- `utils/pdf_converter/tencent_pdf_converter.py`
- `utils/pdf_converter/test_mode_pdf_converter.py`

### 6. LangGraph 检查点工具：`utils/checkpoint_saver/`（整个目录，5 个文件，仅 `BaseAgent` 使用）
- `utils/checkpoint_saver/base_cs_builder.py`
- `utils/checkpoint_saver/cs_provider.py`
- `utils/checkpoint_saver/mysql_cs_builder.py`
- `utils/checkpoint_saver/sqlite_cs_builder.py`
- `utils/checkpoint_saver/test_mode_checkpoint_saver.py`

### 7. 本地缓存存储工具：`utils/local_storage/`（整个目录，4 个文件，仅 AI Agent 节点使用）
- `utils/local_storage/base_local_storage_helper.py`
- `utils/local_storage/local_storage_helper_provider.py`
- `utils/local_storage/local_storage_helper_v1.py`
- `utils/local_storage/test_mode_local_storage_helper.py`

## 二、不可整文件删除，但需同步清理引用的文件

执行上述删除时，以下文件需要修改以移除对 AI 模块的引用（否则服务无法正常启动）：

- `server/main.py`：移除 `agents_router` 的导入与挂载（`app.include_router(agents_router, ...)`）。
- `server/app/routers/files.py`：
  - 移除 `ai.agents.*`、`langchain_core`、`LocalStorageHelperProvider`、`LOCAL_STORAGE_HELPER_TYPE` 相关导入；
  - 移除 `agents_router` 及其下的 4 个接口（`/interview-analysis`、`/paper-translate`、`/archives`、`/results`）；
  - *可选*：若同时不再需要查询历史 AI 任务及下载历史 AI 产物，可一并移除 `requests_router`（`GET /api/requests/`）以及 `downloads_router` 中的 `/archives/{archive_id}`、`/results/{result_id}`。
- `server/app/models/file.py`：移除 `InterviewAnalysisAgentRequest`、`PaperTranslateAgentRequest`、`RequestInfo`（若同时移除历史任务/产物查询，可一并移除 `ArchiveResponse`、`ResultResponse`、`RequestResponse`）。
- `server/const.py`：移除未再使用的 `LOCAL_STORAGE_HELPER_TYPE`。
- `pyproject.toml`（可选）：清理仅 AI 模块依赖的第三方库（如 `langgraph`、`langchain-*`、`openai` 等）。
- `configs/*.yml` 与 `utils/misc/settings.py`（可选）：清理仅 AI 使用的配置项（如 OpenRouter/LLM、checkpoint 相关配置）。
