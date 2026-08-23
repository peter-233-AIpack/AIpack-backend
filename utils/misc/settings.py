import os
from typing import Any
import dotenv
import yaml
from pydantic import BaseModel, Field

from utils.misc.exceptions import AIPackException, StatusCode


def load_config():
    """
    加载配置文件
    Returns:
        dict: 配置字典
    """
    dotenv.load_dotenv()

    def get_config_path() -> str:
        """
        根据环境变量 AIPACK_CONF_NAME 确定配置文件路径

        Returns:
            str: 配置文件路径
        """
        conf_name = os.getenv('AIPACK_CONF_NAME', 'default')
        conf_file_name = f"{conf_name}.yml"
        config_path = f"configs/{conf_file_name}"
        if not os.path.exists(config_path):
            raise FileNotFoundError(
                f"config file {config_path} not found, try change AIPACK_CONF_NAME to other value or add corresponding config file")
        return config_path

    config_path = get_config_path()
    conf = None
    with open(config_path, 'r', encoding='utf-8') as f:
        conf = yaml.safe_load(f)

    def replace_env_var(conf: dict[str, Any]) -> dict[str, Any]:
        """
        递归替换配置字典中的环境变量

        Args:
            conf: 原始配置字典

        Returns:
            dict: 替换环境变量后的配置字典
        """
        for key, value in conf.items():
            if isinstance(value, str):
                conf[key] = os.path.expandvars(value)
            elif isinstance(value, dict):
                conf[key] = replace_env_var(value)
        return conf

    conf = replace_env_var(conf)
    return conf


conf = load_config()


class Meta(BaseModel):
    # 记录当前使用的配置名（通常与 AIPACK_CONF_NAME 一致）
    config_name: str = Field(alias='config_name')
    # 用于日志/观测的环境字段（避免复用 config_name 的语义）
    environment: str = Field(alias='environment')


class App(BaseModel):
    welcome_message: str = Field(alias='welcome_message')
    invite_code: str = Field(alias='invite_code')


class Paths(BaseModel):
    tmp_root: str = Field(alias='tmp_root')
    log_root: str = Field(alias='log_root')
    user_root: str | None = Field(default=None, alias='user_root')
    resource_root: str | None = Field(default=None, alias='resource_root')


class Tls(BaseModel):
    cert_file_path: str = Field(alias='cert_file_path')
    key_file_path: str = Field(alias='key_file_path')


class Server(BaseModel):
    tls: Tls = Field(alias='tls')


class AuthSecrets(BaseModel):
    user_pw_secret_key: str = Field(alias='user_pw_secret_key')
    jwt_secret_key: str = Field(alias='jwt_secret_key')
    backend_callback_secret: str = Field(alias='backend_callback_secret')


class Auth(BaseModel):
    secrets: AuthSecrets = Field(alias='secrets')


class CosBuckets(BaseModel):
    # 为了配置复用，建议同时提供 5 个桶名；路由层至少需要 direct/private
    log: str = Field(alias='log')
    result: str = Field(alias='result')
    archive: str = Field(alias='archive')
    direct: str = Field(alias='direct')
    private: str = Field(alias='private')


class StorageCos(BaseModel):
    buckets: CosBuckets = Field(alias='buckets')


class Storage(BaseModel):
    cos: StorageCos = Field(alias='cos')


class OpenRouter(BaseModel):
    api_key: str = Field(alias='api_key')


class Llm(BaseModel):
    # 目前仅保留 openrouter（不做 llm 的 per-helper scope）
    openrouter: OpenRouter = Field(alias='openrouter')


class Logging(BaseModel):
    # 当前仅需要 log_root；environment 从 meta.environment 读取
    pass


class Settings(BaseModel):
    meta: Meta = Field(alias='meta')
    app: App = Field(alias='app')
    paths: Paths = Field(alias='paths')
    server: Server = Field(alias='server')
    auth: Auth = Field(alias='auth')
    storage: Storage = Field(alias='storage')
    llm: Llm = Field(alias='llm')
    # 全局强制 test-mode 开关（保留现有语义）
    test_mode: bool = Field(default=False, alias='test_mode')

    # helper scoped 配置：helpers.<category>.<helper_name>
    helpers: dict[str, dict[str, dict[str, Any]]] = Field(default_factory=dict, alias='helpers')

    def get_helper_scope(self, category: str, helper_name: str) -> dict[str, Any]:
        by_category = self.helpers.get(category)
        if by_category is None:
            raise AIPackException(
                StatusCode.PARAMS_INVALID,
                message=f"Missing helper config category: helpers.{category}",
            )
        scope = by_category.get(helper_name)
        if scope is None:
            raise AIPackException(
                StatusCode.PARAMS_INVALID,
                message=f"Missing helper config: helpers.{category}.{helper_name}",
            )
        return scope


settings = Settings.model_validate(conf)
