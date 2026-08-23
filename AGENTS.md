# AIpack Backend Architecture Overview

## 1. Project Overview

AIpack Backend is a FastAPI-based REST API server providing AI-powered interview analysis and document processing services. The system uses LangGraph for building agent-based workflows with state management and checkpointing.

**Tech Stack:**
- FastAPI + Uvicorn (API framework)
- LangGraph (Agent workflow orchestration)
- MySQL + SQLAlchemy (Primary database)
- SQLite (LangGraph checkpoint saver)
- Tencent Cloud COS (File storage)
- OpenTelemetry (Observability/logging/tracing)

**Core Agents:**
- `InterviewAnalysisAgent`: Transcribes, formats, extracts questions, evaluates answers, and generates reports
- `PaperTranslateAgent`: Converts PDFs to translated markdown documents
- `ASRAgent`: Audio transcription with polishing and aggregation

**Key Modules:**
- `server/` - FastAPI application and routers
- `ai/agents/` - LangGraph-based agent implementations
- `utils/` - Helper providers for storage, databases, LLM, credentials, and logging

## 2. Build & Commands

```bash
# Install dependencies (using uv)
uv sync

# Run development server
uvicorn server.main:app --reload --host 0.0.0.0 --port 8000

# Run with SSL (requires certificates configured)
uvicorn server.main:app --host 0.0.0.0 --port 8000 \
    --ssl-certfile=settings.cert_file_path \
    --ssl-keyfile=settings.key_file_path

# Commit changes (using Commitizen)
git add .
cz commit
```

**Configuration:** Set `AIPACK_CONF_NAME` environment variable to select config from `configs/{name}.yml` (e.g., `macos`, `linux`, `windows`).

## 3. Code Style

**Python Version:** 3.12+

**Naming Conventions:**
- Agent names: snake_case (e.g., `interview_analysis_agent`)
- State classes: PascalCase with suffix (e.g., `InterviewAnalysisState`)
- Node functions: snake_case (e.g., `transcribe_executor`)
- Constants: SCREAMING_SNAKE_CASE

**Key Patterns:**
- Use generic agent base class: `BaseAgent[OverallStateT, InputStateT, OutputStateT]`
- All agents inherit from `BaseAgent` and implement `name()`, `build()`, `_state_to_output()`, `_dict_to_schema()`
- Helper providers follow factory pattern: `XxxProvider.get_helper(TYPE)`
- Context schema uses Pydantic `BaseModel` with `Annotated` fields for state management

**Formatter:** Uses `cz` (Commitizen) with conventional commits format.

## 4. Testing

**Testing Framework:** No formal test framework configured yet (`test.py` exists but not integrated).

**Manual Testing:**
- API docs available at `/api/docs`
- All protected endpoints require JWT Bearer token

## 5. Security

**Authentication:**
- JWT tokens with HS256 algorithm
- 30-minute token expiration
- Password hashing using HMAC-MD5 with secret key

**CORS:** Restricted to `http://localhost:3000` and `http://127.0.0.1:3000`

**Secrets Management:**
- All secrets via environment variables in YAML config
- Required: `JWT_SECRET_KEY`, `USER_PW_SECRET_KEY`, `TENCENT_CLOUD_SECRET_ID/KEY`, `MYSQL_*`
- `INVITE_CODE` required for user registration

**File Storage:**
- Private COS bucket for user data (path: `user_id/uuid.suffix`)
- Public COS bucket for direct access
- Database tracks all file metadata with soft deletes

## 6. Configuration

**Config File Structure** (`configs/{env}.yml`):
```yaml
aipack_conf_name: ${AIPACK_CONF_NAME}  # selects which yml to load
tmp_root: /path/to/temp                 # server local cache
log_root: /path/to/logs                 # daily log files
tencent-cloud:
  secret_id: ${TENCENT_CLOUD_SECRET_ID}
  secret_key: ${TENCENT_CLOUD_SECRET_KEY}
  cos:
    private-bucket-name: aipack-private-*
    direct-bucket-name: aipack-direct-*
    result-bucket-name: aipack-result-*
    archive-bucket-name: aipack-archive-*
    log-bucket-name: aipack-logs-*
database:
  user: ${MYSQL_USER}
  password: ${MYSQL_PASSWORD}
  host: ${MYSQL_HOST}
  port: ${MYSQL_PORT}
  db: ${MYSQL_DB}
secrets:
  user_pw_secret_key: ${USER_PW_SECRET_KEY}
  jwt_secret_key: ${JWT_SECRET_KEY}
```

**Environment Variables Required:**
| Variable | Description |
|----------|-------------|
| `AIPACK_CONF_NAME` | Config environment (macos/linux/windows) |
| `JWT_SECRET_KEY` | JWT signing secret |
| `USER_PW_SECRET_KEY` | Password hashing secret |
| `TENCENT_CLOUD_SECRET_ID/KEY` | Tencent Cloud credentials |
| `MYSQL_USER/PASSWORD/HOST/PORT/DB` | MySQL connection |
| `OPENROUTER_SECRET_KEY` | LLM API key |

**COS Storage Layout:**
- `result_cos_root`: User results (`user_id/ai_name/requestid-filename`)
- `archive_cos_root`: Intermediate archives
- `direct_cos_root`: Public files (`uuid.suffix`)
- `private_cos_root`: Private user files (`user_id/uuid.suffix`)
