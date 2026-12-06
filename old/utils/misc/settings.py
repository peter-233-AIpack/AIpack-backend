import os
from typing import Any
import dotenv
import yaml
from pydantic import BaseModel, Field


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


class Cos(BaseModel):
    log_bucket_name: str = Field(alias='log-bucket-name')
    result_bucket_name: str = Field(alias='result-bucket-name')
    archive_bucket_name: str = Field(alias='archive-bucket-name')
    direct_bucket_name: str = Field(alias='direct-bucket-name')
    private_bucket_name: str = Field(alias='private-bucket-name')


class TencentCloud(BaseModel):
    secret_id: str = Field(alias='secret_id')
    secret_key: str = Field(alias='secret_key')
    cos: Cos = Field(alias='cos')


class Database(BaseModel):
    user: str = Field(alias='user')
    password: str = Field(alias='password')
    host: str = Field(alias='host')
    port: int = Field(alias='port')
    db: str = Field(alias='db')


class Secrets(BaseModel):
    user_pw_secret_key: str = Field(alias='user_pw_secret_key')
    jwt_secret_key: str = Field(alias='jwt_secret_key')
    backend_callback_secret: str = Field(alias='backend_callback_secret')


class Settings(BaseModel):
    aipack_conf_name: str = Field(alias='aipack_conf_name')
    welcome_message: str = Field(alias='welcome_message')
    invite_code: str = Field(alias='invite_code')
    tmp_root: str = Field(alias='tmp_root')
    log_root: str = Field(alias='log_root')
    user_root: str = Field(alias='user_root')
    resource_root: str = Field(alias='resource_root')
    openrouter_api_key: str = Field(alias='openrouter_api_key')
    sqlite_saver_path: str = Field(alias='sqlite_saver_path')
    cert_file_path: str = Field(alias='cert_file_path')
    key_file_path: str = Field(alias='key_file_path')
    test_mode: bool = Field(default=False, alias='test-mode')
    tencent_cloud: TencentCloud = Field(alias='tencent-cloud')
    database: Database = Field(alias='database')
    secrets: Secrets = Field(alias='secrets')


settings = Settings.model_validate(conf)
