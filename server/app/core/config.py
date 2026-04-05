from utils.misc.settings import settings as internal_settings


class Settings:
    # Database
    database_url: str = "mysql+pymysql://user:pass@localhost/db"

    # JWT
    jwt_secret_key: str = internal_settings.secrets.jwt_secret_key
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # COS
    cos_secret_id: str = internal_settings.tencent_cloud.secret_id
    cos_secret_key: str = internal_settings.tencent_cloud.secret_key
    cos_region: str = "ap-beijing"
    cos_bucket_private: str = internal_settings.tencent_cloud.cos.private_bucket_name
    cos_bucket_public: str = internal_settings.tencent_cloud.cos.direct_bucket_name
    cos_bucket_log: str = internal_settings.tencent_cloud.cos.log_bucket_name
    cos_bucket_result: str = internal_settings.tencent_cloud.cos.result_bucket_name
    cos_bucket_archive: str = internal_settings.tencent_cloud.cos.archive_bucket_name

    # Other
    user_password_secret_key: str = internal_settings.secrets.user_pw_secret_key

    class Config:
        env_file = ".env"


settings = Settings()
