import hashlib
import hmac
import json
import zlib
from contextlib import contextmanager
from enum import Enum
from typing import TypedDict

from sqlalchemy import create_engine, Column, BigInteger, String, DateTime, Index, Integer, insert, update, select, \
    Text, and_
from sqlalchemy.dialects.mssql import TINYINT
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
import datetime
from sqlalchemy.engine.url import URL

from utils.utils import settings

Base = declarative_base()

USER_PW_SECRET_KEY: str = settings.secrets.user_pw_secret_key


class Gender(Enum):
    UNKNOWN = 0
    MALE = 1
    FEMALE = 2


class Bool(Enum):
    FALSE = 0
    TRUE = 1


class RequestStatus(Enum):
    PENDING = 0
    RUNNING = 1
    COMPLETED = 2
    FAILED = 3
    CANCELLED = 4


class UploadStatus(Enum):
    UPLOADING = 0
    COMPLETED = 1
    FAILED = 2


class Role(Enum):
    ADMIN = 1
    CLIENT = 2


class User(Base):
    __tablename__ = 'user'
    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    gender = Column(TINYINT, nullable=False, default=Gender.UNKNOWN.value)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE.value)
    role = Column(TINYINT, nullable=False)

    __table_args__ = (
        Index('idx_email', 'email', 'is_deleted', unique=True),
        Index('idx_created_at', 'is_deleted', 'created_at'),
    )


class Files(Base):
    __tablename__ = 'files'
    file_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    is_public = Column(TINYINT, nullable=False, default=Bool.FALSE.value)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE.value)
    cos_cleanup_completed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index('idx_user_id_is_public', 'user_id', 'is_public', 'is_deleted', 'created_at'),
        Index('idx_created_at', 'is_deleted', 'created_at'),
        Index('idx_cos_cleanup', 'is_deleted', 'cos_cleanup_completed_at'),
    )


class Archives(Base):
    __tablename__ = 'archives'
    archive_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    ai_name = Column(String(255), nullable=False)
    ai_name_crc = Column(Integer, nullable=False)
    request_id = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE.value)

    __table_args__ = (
        Index('idx_userid_ainame', 'user_id', 'ai_name_crc', 'is_deleted', 'created_at'),
        Index('idx_userid', 'user_id', 'is_deleted', 'created_at'),
        Index('idx_reqid', 'user_id', 'request_id', 'created_at', mysql_length={'request_id': 12}),
        Index('idx_created_at', 'is_deleted', 'created_at'),
    )


class Results(Base):
    __tablename__ = 'results'
    result_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    ai_name = Column(String(255), nullable=False)
    ai_name_crc = Column(Integer, nullable=False)
    request_id = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE.value)

    __table_args__ = (
        Index('idx_userid_ainame', 'user_id', 'ai_name_crc', 'is_deleted', 'created_at'),
        Index('idx_userid', 'user_id', 'is_deleted', 'created_at'),
        Index('idx_reqid', 'user_id', 'request_id', 'created_at', mysql_length={'request_id': 12}),
        Index('idx_created_at', 'is_deleted', 'created_at'),
    )


class Requests(Base):
    __tablename__ = 'requests'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    request_id = Column(String(255), nullable=False)
    user_id = Column(BigInteger, nullable=False)
    status = Column(TINYINT, nullable=False)
    begin = Column(Text, nullable=False)
    begin_ainame = Column(String(255), nullable=True)
    begin_ainame_crc = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    completed_at = Column(DateTime, nullable=True)
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE.value)

    __table_args__ = (
        Index('idx_reqid', 'user_id', 'request_id', 'created_at', mysql_length={'request_id': 12}),
        Index('idx_userid', 'user_id', 'is_deleted', 'created_at'),
        Index('idx_begin_ainame', 'begin_ainame_crc', 'is_deleted', 'created_at'),
        Index('idx_userid_begin_ainame', 'user_id', 'begin_ainame_crc', 'is_deleted', 'created_at'),
    )


class Uploads(Base):
    __tablename__ = 'uploads'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    upload_path = Column(String(255), nullable=False)
    user_id = Column(BigInteger, nullable=False)
    is_public = Column(TINYINT, nullable=False, default=Bool.FALSE.value)
    origin_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.now(datetime.UTC))
    status = Column(TINYINT, nullable=False, default=UploadStatus.UPLOADING.value)

    __table_args__ = (
        Index('idx_upload_path', 'upload_path', mysql_length=30),
        Index('idx_user_id', 'user_id', 'status', 'created_at'),
        Index('idx_status', 'status', 'created_at'),
    )


# Database connection
MYSQL_USER = settings.database.user
MYSQL_PASSWORD = settings.database.password
MYSQL_HOST = settings.database.host
MYSQL_DB = settings.database.db
MYSQL_PORT = settings.database.port

if not all([MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_DB]):
    raise ValueError("Missing MySQL connection details in environment variables")

url = URL.create(
    drivername="mysql+pymysql",
    username=MYSQL_USER,
    password=MYSQL_PASSWORD,
    host=MYSQL_HOST,
    database=MYSQL_DB,
    port=MYSQL_PORT,
)
engine = create_engine(url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class DBStorageHelper:
    # User methods
    def create_user(self, username, email, password, gender=0):
        with get_session() as session:
            user = User(username=username, email=email, gender=gender, password_hash=password, role=Role.CLIENT.value)
            session.add(user)
            session.commit()
            session.refresh(user)
            return user

    def get_user_by_id(self, user_id):
        with get_session() as session:
            return session.query(User).filter(User.user_id == user_id).first()

    def get_user_by_email(self, email) -> User | None:
        with get_session() as session:
            return session.query(User).filter(User.email == email, User.is_deleted == 0).first()

    def soft_delete_user(self, user_id):
        with get_session() as session:
            stmt = update(User).where(User.user_id == user_id).values(is_deleted=1)
            result = session.execute(stmt)
            session.commit()

            return result.rowcount > 0

    # File methods
    def create_file(self, user_id, file_name, file_path, is_public=0) -> Files:
        file = Files(user_id=user_id, file_name=file_name, file_path=file_path, is_public=is_public)
        with get_session() as session:
            session.add(file)
            session.commit()
            session.refresh(file)
            return file

    def get_file_by_id(self, file_id: int) -> Files | None:
        with get_session() as session:
            return session.query(Files).filter(Files.file_id == file_id, Files.is_deleted == 0).first()

    def soft_delete_file(self, file_id: int):
        with get_session() as session:
            stmt = update(Files).where(Files.file_id == file_id).values(is_deleted=1)
            result = session.execute(stmt)
            session.commit()

            return result.rowcount > 0

    def mark_cos_cleanup_completed(self, file_id: int) -> bool:
        with get_session() as session:
            stmt = update(Files).where(Files.file_id == file_id).values(
                cos_cleanup_completed_at=datetime.datetime.now(datetime.UTC)
            )
            result = session.execute(stmt)
            session.commit()
            return result.rowcount > 0

    def list_files_by_user(self, user_id, is_public=0, skip=0, limit=100) -> list[Files]:
        with get_session() as session:
            stmt = select(Files).where(
                Files.user_id == user_id, Files.is_public == is_public, Files.is_deleted == 0
            ).order_by(
                Files.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    # Archive methods
    def create_archive(self, user_id: int, ai_name: str, request_id: str, file_name: str, file_path: str) -> Archives:
        ai_name_crc = zlib.crc32(ai_name.encode())
        archive = Archives(user_id=user_id, ai_name=ai_name, ai_name_crc=ai_name_crc, request_id=request_id,
                           file_name=file_name, file_path=file_path)
        with get_session() as session:
            session.add(archive)
            session.commit()
            session.refresh(archive)
            return archive

    def get_archive_by_id(self, archive_id) -> Archives:
        with get_session() as session:
            stmt = select(Archives).where(Archives.archive_id == archive_id, Archives.is_deleted == 0)
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def list_archives_by_user_and_ai(self, user_id, ai_name, skip=0, limit=100) -> list[Archives]:
        ai_name_crc = zlib.crc32(ai_name.encode())
        with get_session() as session:
            stmt = select(Archives).where(
                Archives.user_id == user_id, Archives.ai_name_crc == ai_name_crc, Archives.is_deleted == 0
            ).order_by(
                Archives.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_archives_by_user(self, user_id, skip=0, limit=100) -> list[Archives]:
        with get_session() as session:
            stmt = select(Archives).where(
                Archives.user_id == user_id, Archives.is_deleted == 0
            ).order_by(
                Archives.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_archives_by_request_id(self, user_id: int, request_id: str, skip=0, limit=100) -> list[Archives]:
        with get_session() as session:
            stmt = select(Archives).where(
                and_(Archives.user_id == user_id,
                     Archives.request_id.like(f'{request_id}%'),
                     Archives.is_deleted == 0)
            ).order_by(
                Archives.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    # Result methods
    def create_result(self, user_id, ai_name, request_id, file_name, file_path):
        ai_name_crc = zlib.crc32(ai_name.encode())
        result = Results(user_id=user_id, ai_name=ai_name, ai_name_crc=ai_name_crc, request_id=request_id,
                         file_name=file_name, file_path=file_path)
        with get_session() as session:
            session.add(result)
            session.commit()
            session.refresh(result)
            return result

    def get_result_by_id(self, result_id) -> Results:
        with get_session() as session:
            stmt = select(Results).where(
                Results.result_id == result_id, Results.is_deleted == 0
            )
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def list_results_by_user_and_ai(self, user_id, ai_name, skip=0, limit=100) -> list[Results]:
        ai_name_crc = zlib.crc32(ai_name.encode())
        with get_session() as session:
            stmt = select(Results).where(
                Results.user_id == user_id, Results.ai_name_crc == ai_name_crc, Results.is_deleted == 0
            ).order_by(
                Results.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_results_by_user(self, user_id, skip=0, limit=100) -> list[Results]:
        with get_session() as session:
            stmt = select(Results).where(
                Results.user_id == user_id, Results.is_deleted == 0
            ).order_by(
                Results.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_results_by_request_id(self, user_id: int, request_id: str, skip=0, limit=100) -> list[Results]:
        with get_session() as session:
            stmt = select(Results).where(
                and_(Results.user_id == user_id,
                     Results.request_id.like(f'{request_id}%'),
                     Results.is_deleted == 0)
            ).order_by(
                Results.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    # Request methods
    def create_request(self, user_id: int, request_id: str, status: int, begin: TypedDict,
                       begin_ainame: str = None) -> Requests:
        begin_str = json.dumps(begin, ensure_ascii=False)
        begin_ainame_crc = zlib.crc32(begin_ainame.encode()) if begin_ainame else None
        request = Requests(
            user_id=user_id,
            request_id=request_id,
            status=status,
            begin=begin_str,
            begin_ainame=begin_ainame,
            begin_ainame_crc=begin_ainame_crc
        )
        with get_session() as session:
            session.add(request)
            session.commit()
            session.refresh(request)
            return request

    def get_request_by_id(self, request_db_id: int) -> Requests:
        with get_session() as session:
            stmt = select(Requests).where(
                Requests.id == request_db_id, Requests.is_deleted == 0
            )
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def get_request_by_request_id(self, user_id: int, request_id: str) -> Requests:
        with get_session() as session:
            stmt = select(Requests).where(
                and_(Requests.user_id == user_id,
                     Requests.request_id.like(f'{request_id}%'),
                     Requests.is_deleted == 0)
            )
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def list_requests_by_user(self, user_id: int, skip=0, limit=100) -> list[Requests]:
        with get_session() as session:
            stmt = select(Requests).where(
                Requests.user_id == user_id, Requests.is_deleted == 0
            ).order_by(
                Requests.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_requests_by_begin_ainame(self, begin_ainame: str, skip=0, limit=100) -> list[Requests]:
        begin_ainame_crc = zlib.crc32(begin_ainame.encode())
        with get_session() as session:
            stmt = select(Requests).where(
                Requests.begin_ainame_crc == begin_ainame_crc, Requests.is_deleted == 0
            ).order_by(
                Requests.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_requests_by_user_and_begin_ainame(self, user_id: int, begin_ainame: str, skip=0, limit=100) -> list[
        Requests]:
        begin_ainame_crc = zlib.crc32(begin_ainame.encode())
        with get_session() as session:
            stmt = select(Requests).where(
                Requests.user_id == user_id, Requests.begin_ainame_crc == begin_ainame_crc, Requests.is_deleted == 0
            ).order_by(
                Requests.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def update_request_status(self, request_db_id: int, status: int) -> bool:
        with get_session() as session:
            stmt = update(Requests).where(
                Requests.id == request_db_id, Requests.is_deleted == 0
            ).values(status=status)
            result = session.execute(stmt)
            session.commit()
            return result.rowcount > 0

    def update_request_completed_at(self, request_db_id: int) -> bool:
        with get_session() as session:
            stmt = update(Requests).where(
                Requests.id == request_db_id, Requests.is_deleted == 0
            ).values(completed_at=datetime.datetime.now(datetime.UTC))
            result = session.execute(stmt)
            session.commit()
            return result.rowcount > 0

    # Upload methods
    def create_upload(self, upload_path: str, user_id: int, origin_name: str, is_public: int = 0) -> Uploads:
        upload = Uploads(upload_path=upload_path, user_id=user_id, origin_name=origin_name, is_public=is_public)
        with get_session() as session:
            session.add(upload)
            session.commit()
            session.refresh(upload)
            return upload

    def get_upload_by_id(self, upload_id: int) -> Uploads:
        with get_session() as session:
            stmt = select(Uploads).where(Uploads.id == upload_id)
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def get_upload_by_path(self, upload_path: str) -> Uploads:
        with get_session() as session:
            stmt = select(Uploads).where(Uploads.upload_path == upload_path)
            result = session.execute(stmt).scalar_one_or_none()
            return result

    def update_upload_status(self, upload_id: int, status: int) -> bool:
        with get_session() as session:
            stmt = update(Uploads).where(Uploads.id == upload_id).values(status=status)
            result = session.execute(stmt)
            session.commit()
            return result.rowcount > 0

    def list_uploads_by_user(self, user_id: int, status: int = None, skip: int = 0, limit: int = 100) -> list[Uploads]:
        with get_session() as session:
            conditions = [Uploads.user_id == user_id]
            if status is not None:
                conditions.append(Uploads.status == status)
            stmt = select(Uploads).where(*conditions).order_by(
                Uploads.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def list_uploads_by_status(self, status: int, skip: int = 0, limit: int = 100) -> list[Uploads]:
        with get_session() as session:
            stmt = select(Uploads).where(Uploads.status == status).order_by(
                Uploads.created_at.desc()
            ).offset(skip).limit(limit)
            results = session.execute(stmt).scalars().all()
            return list(results)

    def update_upload_status_by_path(self, upload_path: str, status: int) -> bool:
        with get_session() as session:
            stmt = update(Uploads).where(Uploads.upload_path == upload_path).values(status=status)
            result = session.execute(stmt)
            session.commit()
            return result.rowcount > 0
