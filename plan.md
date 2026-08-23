# 计划：为 utils 各类 Helper（排除 LLM）引入“按 helper_name 分 scope”的配置

说明：本轮只维护该计划文件，不执行任何代码/配置改动；你可以直接按此文件自行评审。

## 同步到仓库根目录 plan.md

由于当前处于 Plan Mode（只允许修改 `/mnt/session/plan.md`），无法直接写入仓库文件。

当允许执行（退出 Plan Mode）后，同步方式有两种：

1. 我直接把本文件内容同步到仓库根目录 `plan.md`（推荐，避免手动复制）。
2. 你手动复制 `/mnt/session/plan.md` 的全部内容覆盖到仓库根目录 `plan.md`。

## 背景与目标

你希望：`utils/` 下每个 helper（**排除 `utils/llm`**）都拥有自己的“作用域配置”，并且 **某个 helper_name 的实现只能读取自己 scope 内的配置**，避免从全局 `settings` 读取与自己无关的字段。

当前现状：大量 helper 在 import 时读取全局 `settings` 并固化为模块级变量/单例（例如 `utils/asr/tencent_asr_helper.py:13`、`utils/pdf_converter/tencent_pdf_converter.py:15`、`utils/db_storage/mysql_db_storage_helper.py:112`），导致：

- 无法为同一 domain 的不同 helper_name 提供差异化配置
- 配置切换无法生效（import-time 已冻结）
- import 即可能触发外部依赖（例如 MySQL engine 创建）

本计划将把配置读取收敛到 provider/settings 层，通过“运行时注入”把 scope 配置传入 builder/helper。

---

## 范围

**包含（排除 LLM）**：

- `utils/asr/*`
- `utils/cos_storage/*`
- `utils/credential/*`
- `utils/db_storage/*`
- `utils/checkpoint_saver/*`
- `utils/pdf_converter/*`
- `utils/local_storage/*`

**不包含**：

- `utils/llm/*`（按你的要求不做 scope 化改造）

---

## 设计：YAML 中新增 helpers 节点（dict-of-dicts，避免 list）

约束：当前 env 展开逻辑只处理 `dict`/`str`，不处理 `list`（`utils/misc/settings.py:36`），因此 scope 配置必须采用映射结构。

你新增的约束/偏好：

1. **非 helper 配置里不再保留 `storage` 分组**：COS 相关 bucket 等信息应归入 helper scope（因为 COS helper 也需要它）。
2. **helper 配置不再按 helper 类型（asr/cos_storage/...）分层**：希望都放在 `helpers` 下面的同一层级，避免不同 helper 类型之间无法共享同一份配置。

据此，本计划将 helpers 结构调整为：

```yaml
helpers:
  <helper_name>:
    ... scoped config (可被不同 helper 类型共享) ...
```

示例（只展示结构；字段以各 helper 实际需要为准；同一个 `<helper_name>` 可能被多类 helper 复用，例如 `tencent` 同时被 ASR/COS/Credential/PDF 使用）：

```yaml
helpers:
  tencent: &tencent
    # 通用腾讯云凭证：供 credential/cos/asr/pdf 等多个 helper 共享
    secret_id: ${TENCENT_CLOUD_SECRET_ID}
    secret_key: ${TENCENT_CLOUD_SECRET_KEY}
    region: ap-beijing

    # COS 相关（原本属于 storage，现在归入 helper scope）
    buckets: &cos_buckets
      log: aipack-logs-1330865413
      result: aipack-result-1330865413
      archive: aipack-archive-1330865413
      direct: aipack-direct-1330865413
      private: aipack-private-1330865413
    scheme: https

    # ASR 相关（同样放在 tencent scope 内）
    engine_model_type: 16k_zh

  tencent-dynamic:
    <<: *tencent
    # 覆写/补充 dynamic helper 需要的字段
    # e.g. buckets: { ... }

  mysql:
    host: ${MYSQL_HOST}
    port: ${MYSQL_PORT}
    user: ${MYSQL_USER}
    password: ${MYSQL_PASSWORD}
    db: ${MYSQL_DB}
    pool_pre_ping: true

  sqlite:
    path: /path/to/saver.db
    check_same_thread: false

  v1:
    tmp_root: /path/to/tmp

  test-mode:
    # 建议把 test-mode 运行时必需的最小字段都放在这里，避免 provider 强制切换后缺字段崩溃
    tmp_root: /path/to/tmp
```

复用公共凭证/参数时，推荐用 YAML anchors/merge（`&x`/`<<: *x`），避免复制粘贴；同时由于不同 helper 类型会复用同一个 `<helper_name>`，这份 scope 天然就是“共享配置”的载体。

---

## 非 helper 配置怎么处理（本计划补充）

本计划的重点是“helper scoped 配置”，但仓库里确实存在一批 **业务/服务层直接依赖** 的配置，它们不应该放进 `helpers.*`，而应保留为“全局/应用级配置”。目前代码中的直接引用点包括：

- `server/main.py:126`：`settings.app.welcome_message`
- `server/app/routers/auth.py:19`：`settings.app.invite_code`
- `server/main.py:135`、`server/main.py:136`：`settings.server.tls.cert_file_path` / `settings.server.tls.key_file_path`
- `server/app/core/security.py:17`、`server/app/core/security.py:28`、`server/app/dependencies/auth.py:26`：`settings.auth.secrets.*`（密码盐/JWT secret）
- `server/app/routers/files.py:139`：`settings.auth.secrets.backend_callback_secret`（COS 回调验签）
- `utils/log/setup.py:14`、`utils/log/setup.py:134`：`settings.meta.environment` / `settings.paths.log_root`（日志环境与落盘目录）
- `ai/agents/base_agent.py:288`：`settings.paths.tmp_root`（agent graph 输出路径）

### 推荐分区（按你的要求调整后）

为了让“非 helper 配置”同样清晰，建议在 YAML 中把它们按语义分组（示例）：

```yaml
app:
  welcome_message: ...
  invite_code: ...

paths:
  tmp_root: ...
  log_root: ...
  # user_root/resource_root 等也可归入这里

server:
  tls:
    cert_file_path: ...
    key_file_path: ...

auth:
  secrets:
    user_pw_secret_key: ...
    jwt_secret_key: ...
    backend_callback_secret: ...

# 注意：不再保留全局 storage 分组；COS bucket 等信息归入 helpers.<cos_helper_name>.buckets
```

说明：当前仓库 `Settings` 仍是扁平结构（例如 `welcome_message` 在顶层），因此如果要把这些字段也分组，必然会涉及 `utils/misc/settings.py` 的 schema 与大量 `settings.xxx` 调用点改造。

### 本计划的落地策略（本次一起迁移）

本次将 **同时完成**：

- helper 配置 scope 化（`helpers.<helper_name>`，不再按类型分层）
- 非 helper 配置分组标准化（`meta/app/paths/server/auth/logging/llm` 等；不包含 storage）

这会带来更大改动面，但可以一次性把“配置结构/命名/边界”统一下来，避免先改 helper 再改全局导致的二次迁移成本。

注意：脚本区存在 `from utils.utils import settings` 的旧入口（见 `scripts/upload_logs_to_cos.py:10`、`scripts/cleanup_cos_script.py:14`），在做“非 helper 配置标准化”时需要一起统一到 `utils/misc/settings.py`，否则可能出现“脚本与服务加载不同配置源”的问题。

---

## 实现步骤（严格一次性迁移）

## 决策（已确认）

- `test_mode` 改为**按 domain 单独控制**：仅对开启的 domain，将该 domain 的 provider 强制使用 `helper_name="test-mode"`。
- 严格模式：**不允许 fallback**。缺少 `helpers.<helper_name>` 时直接报错。
- `helper_name` 的定义：就是 provider 入参字符串（例如 `tencent/mysql/sqlite/v1/test-mode`）。
- 配置结构迁移方式：**严格一次性迁移**。`meta/app/paths/server/auth/logging/llm + helpers` 缺任何字段即在启动时失败，不提供旧结构兼容。

### 1) 配置层：扩展 Settings 并提供 scope API（严格模式）

修改：`utils/misc/settings.py`

- 将现有 `Settings` 重构为“应用级分组 + helpers scoped”两部分：
  - 应用级分组（非 helper）：`meta/app/paths/server/auth/logging/llm`（字段见下方第 1.1 小节；不包含 storage）
  - helper scoped：`helpers: dict[str, dict[str, Any]]`（默认 `{}`），顶层 key 为 `helper_name`（例如 `tencent/mysql/sqlite/v1/test-mode`）
- 增加方法：
  - `settings.get_helper_scope(helper_name: str) -> dict[str, Any]`：严格读取 `helpers.<helper_name>`
  - `settings.get_helper_domain_scope(helper_name: str, domain: str) -> dict[str, Any]`：严格读取 `helpers.<helper_name>.<domain>`，并与可选 `helpers.<helper_name>.common` 做浅合并（`domain` 优先）
- 严格模式行为：
  - `helpers.<helper_name>` 缺失：抛 `AIPackException`，提示缺少路径 `helpers.<helper_name>`
  - `helpers.<helper_name>.<domain>` 缺失：抛 `AIPackException`，提示缺少路径 `helpers.<helper_name>.<domain>`

#### 1.0 test_mode（按 domain 控制）

约束：env 展开逻辑不支持 list，因此 `test_mode` 仍使用 dict。

新增配置结构（示意）：

```yaml
test_mode:
  enabled: true
  domains:
    local_storage: true
    cos_storage: false
    asr: false
    credential: false
    pdf_converter: false
    db_storage: false
    checkpoint_saver: false
```

并在 `Settings` 中提供方法（示意）：

- `settings.is_test_mode(domain: str) -> bool`
  - `enabled=false` 时恒为 `false`
  - `enabled=true` 时取 `domains.get(domain, false)`

#### 1.1 非 helper 配置的 schema（本次一并迁移）

基于当前直接引用点（见“非 helper 配置怎么处理”一节的 file:line），建议在 `Settings` 中至少包含：

- `meta.config_name`：配置名（仍来自 `${AIPACK_CONF_NAME}`），也可额外提供 `meta.environment` 供 logging 使用
- `app.welcome_message`
- `app.invite_code`
- `paths.tmp_root`
- `paths.log_root`
- `server.tls.cert_file_path` / `server.tls.key_file_path`
- `auth.secrets.user_pw_secret_key` / `auth.secrets.jwt_secret_key` / `auth.secrets.backend_callback_secret`

说明：`storage` 分组不再保留；bucket 信息走 `helpers.<COS_STORAGE_HELPER_TYPE>.buckets`，并通过 COS helper API 间接提供给路由层（见第 5 节）。

说明：

- 你当前的 `aipack_conf_name` 同时承载了“选择配置文件名”和“日志环境字段”的语义；本次建议把日志环境字段改为 `meta.environment` 或 `logging.environment`，避免语义复用。
- 严格模式下，会要求 configs 中提供上述所有分组字段；不提供会在 `Settings.model_validate(...)` 阶段直接失败。

### 2) Provider 层：在运行时注入 scope

对每个 provider 做同样改造：先处理 `settings.is_test_mode(domain)` 的按域覆写，再拿 scope，再调用 builder：

- `utils/asr/asr_helper_provider.py`
- `utils/cos_storage/cos_storage_helper_provider.py`
- `utils/credential/credential_helper_provider.py`
- `utils/db_storage/db_storage_helper_provider.py`
- `utils/checkpoint_saver/cs_provider.py`
- `utils/pdf_converter/pdf_converter_provider.py`
- `utils/local_storage/local_storage_helper_provider.py`

统一逻辑（示意）：

1. `if settings.is_test_mode("<domain>"): helper_name = "test-mode"`
2. `scope = settings.get_helper_domain_scope(helper_name, "<domain>")`
3. `return builder.create(**scope, **kwargs)`（或按约定让调用方 kwargs 覆盖 scope）

补充：为了让 `test-mode` 更“开箱即用”，对部分 helper（例如 `local_storage` 的 test helper）可以在 provider 内在缺省情况下自动注入 `tmp_root=settings.paths.tmp_root`；但严格模式下仍建议对会被调用的 domain 显式写出必要字段。

### 3) Builder/Helper 层：消除 import-time settings 依赖

目标：helper 文件里 **不再 `from utils.misc.settings import settings`**，不再有模块级单例 `helper = XxxHelper()`。

重点改造点：

- ASR：`utils/asr/tencent_asr_helper.py`
  - 把 `secret_id/secret_key/region` 改为 `__init__` 参数
  - `TencentAsrHelperBuilder.create(**kwargs)` 根据 kwargs 构造/缓存实例

- PDF：`utils/pdf_converter/tencent_pdf_converter.py`
  - 同上，region/secret 从 kwargs 注入

- Credential：`utils/credential/tencent_credential_helper.py`
  - 同上

- COS：`utils/cos_storage/tencent_cos_storage_helper.py` 与 `utils/cos_storage/tencent_dynamic_cos_storage_helper.py`
  - bucket 映射与鉴权参数不再从全局读取
  - helper 持有自己的 bucket 映射（实例属性）

- DB Storage：`utils/db_storage/mysql_db_storage_helper.py`
  - 移除 import-time 创建 `engine/SessionLocal`
  - 在 helper 实例内部或 builder.create 时创建 engine/session，并可按 DSN 缓存
  - 确保仅 import 模块不会触发连库

- Checkpoint saver：`utils/checkpoint_saver/mysql_cs_builder.py`、`utils/checkpoint_saver/sqlite_cs_builder.py`
  - 用 kwargs 替代 `settings.*`

- Local storage：`utils/local_storage/local_storage_helper_v1.py`、`utils/local_storage/test_mode_local_storage_helper.py`
  - `tmp_root` 从 kwargs 注入，不再 import-time 读全局

### 4) 配置文件：逐步迁移 configs/*.yml

- 在 `configs/linux.yml|macos.yml|windows.yml` 中：
  - 迁移并填充所有“非 helper 分组字段”（`meta/app/paths/server/auth/logging/llm`）
  - 增加 `test_mode.enabled` 与 `test_mode.domains.*`（按 domain 控制）
  - 删除 `storage:` 顶层分组（COS buckets 等移入 helper scope）
  - 增加并填充会被调用到的 helper scope：`helpers.<helper_name>`，并在其内部按 domain 分组：
    - `common`（可选，共享字段，例如 secret_id/secret_key）
    - `<domain>`（必须，供 provider 读取，例如 `asr/cos_storage/credential/pdf_converter/db_storage/checkpoint_saver/local_storage`）

说明：严格模式的“必须”是**按调用链生效**：只有当某个 provider 实际调用了 `get_helper_domain_scope(helper_name, domain)`，才要求该 domain 必须存在；未使用的 helper/domain 不要求在配置里补空 `{}`。

#### 4.1 共享配置复用（但不破坏 helper 只读 scope）

因为多个 helper 会共享同一套凭证/桶配置，建议用 YAML anchors/merge 做“值复用”，并把复用后的结果放在同一个 `helpers.<helper_name>` scope 中（例如 `helpers.tencent`）：

- 在 YAML 定义 `&tencent` / `&cos_buckets`，由 `helpers.tencent` 持有；`helpers.tencent-dynamic` 等可 `<<: *tencent` 复用。

这样不同 helper 类型只要传入同一个 `helper_name="tencent"`，就天然共享同一份配置。

### 5) 非 helper 调用点改造（本次一并完成）

由于 `Settings` 将从扁平改为分组结构，需要同步更新所有非 helper 代码的读取路径（典型）：

- `server/main.py:126`：`settings.app.welcome_message`
- `server/app/routers/auth.py:19`：`settings.app.invite_code`
- `server/main.py:135`、`server/main.py:136`：`settings.server.tls.*`
- `server/app/core/security.py:17`、`server/app/core/security.py:28`、`server/app/dependencies/auth.py:26`：`settings.auth.secrets.*`
- `server/app/routers/files.py:115`：不再读取 `settings.storage.*`，改为从 `CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)` 获取 bucket 名（建议新增 `BaseCosStorageHelper.get_bucket(storage_type: CosStorageType) -> str`，由 cos helper 自己基于 scope 中的 `buckets` 返回）
- `server/app/routers/files.py:139`：`settings.auth.secrets.backend_callback_secret`
- `utils/log/setup.py:14`、`utils/log/setup.py:134`：`settings.meta.environment` / `settings.paths.log_root`
- `ai/agents/base_agent.py:288`：`settings.paths.tmp_root`

脚本区 `scripts/*` 也需要统一 settings 入口与字段路径（尤其 `log_root`）。

---

## 验证方案（端到端）

1. 静态检查：确保除 `utils/misc/settings.py` 与 providers 外，其它 helper 文件中不再出现 `settings.` 或 `from utils.misc.settings import settings`。
2. import 安全：`import utils.db_storage.mysql_db_storage_helper` 不应触发数据库连接/engine 创建。
3. 运行 smoke：启动服务（`uvicorn server.main:app --reload`），访问根路由与 `/api/docs`。
4. 链路回归：
   - DB：`DbStorageHelperProvider.get_helper("mysql")` 在配置正确时可正常访问
   - Saver：`CheckpointSaverProvider.get_saver("sqlite"|"mysql")`
   - COS：`CosStorageHelperProvider.get_helper("tencent")` 可构造并具备基本方法调用
5. test_mode 回归：当 `test_mode.enabled=true` 且 `test_mode.domains.<domain>=true` 时，**该 domain 对应的 provider** 强制走 `helper_name="test-mode"`；未开启的 domain 不受影响。

补充检查：
- 全仓搜索不得残留 `settings.storage` 与 configs 顶层 `storage:`。
- 全仓搜索不得残留旧签名 `get_helper_scope("`（带 category 的调用）。

---

## 风险与对策

- import-time 单例/全局变量风险：当前多处在 import 时读取 settings 并创建单例；改造必须将“读取 scope + 创建实例”移动到 builder.create。
- MySQL import 触发 engine 创建风险：必须重构 `utils/db_storage/mysql_db_storage_helper.py`，保证仅 import 不会初始化外部连接；否则严格模式下即便 YAML 配置齐全，也可能因为 import 顺序导致难以定位的错误。

---

## 需要你确认的点（已确认）

（无）
