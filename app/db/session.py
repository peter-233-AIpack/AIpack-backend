from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import DatabaseConfig, get_settings


def build_database_url(db_cfg: DatabaseConfig) -> str | URL:
    if db_cfg.provider == "sqlite":
        if db_cfg.sqlite_path == ":memory:":
            return "sqlite+pysqlite:///:memory:"
        return f"sqlite+pysqlite:///{db_cfg.sqlite_path}"

    if db_cfg.provider == "mysql":
        if not all([db_cfg.user, db_cfg.password, db_cfg.host, db_cfg.db]):
            raise ValueError("Missing MySQL connection parameters in configuration.")
        return URL.create(
            drivername="mysql+pymysql",
            username=db_cfg.user,
            password=db_cfg.password,
            host=db_cfg.host,
            port=db_cfg.port,
            database=db_cfg.db,
            query={"charset": "utf8mb4"},
        )

    if db_cfg.provider == "postgresql":
        if not all([db_cfg.user, db_cfg.password, db_cfg.host, db_cfg.db]):
            raise ValueError("Missing PostgreSQL connection parameters in configuration.")
        return URL.create(
            drivername="postgresql+psycopg",
            username=db_cfg.user,
            password=db_cfg.password,
            host=db_cfg.host,
            port=db_cfg.port,
            database=db_cfg.db,
        )

    raise ValueError(f"Unsupported database provider: {db_cfg.provider}")


def create_db_engine(db_cfg: DatabaseConfig) -> Engine:
    url = build_database_url(db_cfg)
    if db_cfg.provider == "sqlite":
        return create_engine(
            url,
            echo=db_cfg.echo,
            connect_args={"check_same_thread": False},
        )
    return create_engine(
        url,
        echo=db_cfg.echo,
        pool_pre_ping=True,
        pool_recycle=3600,
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    settings = get_settings()
    return create_db_engine(settings.database)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, expire_on_commit=False)


def get_db_session() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
