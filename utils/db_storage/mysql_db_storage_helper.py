import datetime as dt
from typing import override, cast, Any
from pydantic import BaseModel
from sqlalchemy.dialects.mysql import TINYINT
from utils.db_storage.base_db_storage_helper import BaseDbStorageHelper, Gender, Role, Bool, UploadStatus, \
    BaseDbStorageHelperBuilder, UserDo, FilesDo, ArchivesDo, ResultsDo, RequestsDo, UploadsDo, to_do, to_do_list, \
    RequestStatus
from contextlib import contextmanager
from sqlalchemy import URL, create_engine, Column, BigInteger, String, DateTime, insert, select, update, Text
from sqlalchemy.orm import sessionmaker, declarative_base
from utils.misc.exceptions import AIPackException, StatusCode


def get_invalid_index_msg(indices: tuple[tuple[str, ...], ...], kwargs: dict[str, Any]) -> str:
    """
    生成索引不合法的错误信息

    Args:
        indices: 每个元素都是一个索引所需的参数名称元组
        kwargs: 索引字段名到实际输入值的映射

    Returns:
        索引不合法的错误信息
        每个匹配错误的索引格式：
        {Index=(field_a=val1, field_b=val2, ...), ExtraParams=(field_c=val3, ...)}

    """
    # 先把每一个index的匹配错误信息都生成出来
    indices_message_list: list[str] = list()
    indices_index_list: list[str] = list()
    indices_extra_list: list[str] = list()
    for index in indices:
        index_str, extra_str = "", ""

        # 生成index_str
        for field in index:
            val = kwargs.get(field, ...)
            index_str += f"{field}={val}, "
        index_str = f"Index=({index_str.rstrip(', ')})"

        # 生成extra_str
        for k, v in kwargs.items():
            if k not in index and v is not ...:
                extra_str += f"{k}={v}, "
        extra_str = f"ExtraParams=({extra_str.rstrip(', ')})"

        indices_index_list.append(index_str)
        indices_extra_list.append(extra_str)

    # 组合indices_index_list和indices_extra_list
    for index_str, extra_str in zip(indices_index_list, indices_extra_list):
        indices_message_list.append(f"{{ {index_str}, {extra_str} }}")

    # 拼接为完整字符串
    indices_message_str = ", ".join(indices_message_list)

    # 添加解释信息，获取最终错误信息
    final_str = f"索引全部匹配失败，索引尝试：{indices_message_str}"
    return final_str


def get_valid_index(indices: tuple[tuple[str, ...], ...], kwargs: dict[str, Any]) -> tuple[str, ...] | None:
    """
    获取第一个匹配的索引

    Args:
        indices: 索引对应的所需参数，需要确保参数顺序也是正确的
        kwargs: 参数名和参数值的映射

    Returns:
        第一个匹配的索引字段名参数元组，如果没有匹配的索引则返回 None

    """
    for index in indices:
        # 首先确保kwargs不包含除index中的参数以外的其他参数
        no_extra_params = True
        for k, v in kwargs.items():
            if k in index:
                continue
            if v is not ...:
                no_extra_params = False
                break

        if not no_extra_params:
            continue

        # 其次确保index涉及到的参数满足最左前缀，... 后面不能有非 ... 的值
        # seq是index的具体传入值，需要保证顺序
        seq = tuple(kwargs.get(field, ...) for field in index)
        fields_len = len(seq)
        last_non_ellipsis_index = -1
        first_ellipsis_index = fields_len
        for i in range(fields_len - 1, -1, -1):
            if seq[i] is not ...:
                last_non_ellipsis_index = i
                break
        for i in range(0, fields_len, 1):
            if seq[i] is ...:
                first_ellipsis_index = i
                break
        left_pref_satisfied = last_non_ellipsis_index + 1 == first_ellipsis_index

        if not left_pref_satisfied:
            continue

        # 这个index是正确的，直接返回
        return index
    return None


engine = None
SessionLocal = None
_ENGINE_CACHE: dict[str, tuple[Any, Any]] = {}


def init_mysql_engine(*,
                      host: str,
                      port: int,
                      user: str,
                      password: str,
                      db: str,
                      pool_pre_ping: bool = True,
                      ) -> None:
    """在运行时初始化 engine/sessionmaker，避免 import-time 连接外部依赖。"""
    global engine, SessionLocal

    cache_key = f"{user}@{host}:{port}/{db}|pool_pre_ping={pool_pre_ping}"
    cached = _ENGINE_CACHE.get(cache_key)
    if cached is not None:
        engine, SessionLocal = cached
        return

    url = URL.create(
        drivername="mysql+pymysql",
        username=user,
        password=password,
        host=host,
        database=db,
        port=port,
    )
    eng = create_engine(url, pool_pre_ping=pool_pre_ping)
    sess = sessionmaker(bind=eng)
    _ENGINE_CACHE[cache_key] = (eng, sess)
    engine, SessionLocal = eng, sess

Base = declarative_base()


class User(Base):
    """
    User 表结构
    """
    __tablename__ = 'user'
    user_id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    gender = Column(TINYINT, nullable=False, default=Gender.UNKNOWN)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE)
    role = Column(TINYINT, nullable=False)


class Files(Base):
    """
    Files 表结构
    """
    __tablename__ = 'files'
    file_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    is_public = Column(TINYINT, nullable=False, default=Bool.FALSE)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE)
    cos_cleanup_completed_at = Column(DateTime, nullable=True)


class Archives(Base):
    """
    Archives 表结构
    """
    __tablename__ = 'archives'
    archive_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    ai_name = Column(String(255), nullable=False)
    request_id = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE)


class Results(Base):
    """
    Results 表结构
    """
    __tablename__ = 'results'
    result_id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    ai_name = Column(String(255), nullable=False)
    request_id = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE)


class Requests(Base):
    """
    Requests 表结构
    """
    __tablename__ = 'requests'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    request_id = Column(String(255), nullable=False)
    user_id = Column(BigInteger, nullable=False)
    status = Column(TINYINT, nullable=False)
    begin = Column(Text, nullable=False)
    begin_ainame = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    completed_at = Column(DateTime, nullable=True)
    errors = Column(String(2000), nullable=True)
    is_deleted = Column(TINYINT, nullable=False, default=Bool.FALSE)
    is_root = Column(TINYINT, nullable=False, default=Bool.FALSE)
    parent = Column(String(255), nullable=True)
    root = Column(String(255), nullable=True)


class Uploads(Base):
    """
    Uploads 表结构
    """
    __tablename__ = 'uploads'
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    upload_path = Column(String(255), nullable=False)
    user_id = Column(BigInteger, nullable=False)
    is_public = Column(TINYINT, nullable=False, default=Bool.FALSE)
    origin_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=dt.datetime.now(dt.UTC))
    status = Column(TINYINT, nullable=False, default=UploadStatus.UPLOADING)


@contextmanager
def get_session():
    if SessionLocal is None:
        raise RuntimeError("MySQL engine not initialized. Call MysqlDbStorageHelperBuilder.create(...) first.")
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class MySqlDbStorageHelper(BaseDbStorageHelper):
    # User Table
    @override
    def create_user(self, username: str, email: str, password_hash: str, gender: int = Gender.UNKNOWN,
                    role: int = Role.CLIENT) -> UserDo:
        with (get_session() as session):
            now = dt.datetime.now(dt.UTC)
            stmt = insert(User).values(
                username=username,
                email=email,
                gender=gender,
                password_hash=password_hash,
                created_at=now,
                is_deleted=Bool.FALSE,
                role=role,
            ).returning(User)
            result = to_do(UserDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
        return result

    @override
    def get_user_by_id(self, user_id: int) -> UserDo:
        with get_session() as session:
            stmt = select(User).where(
                User.user_id == user_id,
            )
            result = to_do(UserDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
        return result

    @override
    def get_user_by_email(self, email: str) -> UserDo:
        with get_session() as session:
            stmt = select(User).where(
                User.email == email,
            )
            result = to_do(UserDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
        return result

    @override
    def delete_user(self, user_id: int) -> bool:
        with get_session() as session:
            stmt = update(User).where(
                User.user_id == user_id,
            ).values(
                is_deleted=Bool.TRUE,
            )
            result = session.execute(stmt)
            session.commit()
        rowcount = cast(int, result.rowcount)
        return rowcount > 0

    # File Table
    @override
    def create_file(self, user_id: int, filename: str, filepath: str, is_public: int) -> FilesDo:
        with get_session() as session:
            now = dt.datetime.now(dt.UTC)
            stmt = insert(Files).values(
                user_id=user_id,
                is_public=is_public,
                file_name=filename,
                file_path=filepath,
                created_at=now,
                is_deleted=Bool.FALSE,
                cos_cleanup_completed_at=None,
            ).returning(Files)
            result = to_do(FilesDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
        return result

    @override
    def get_file_by_id(self, file_id: int) -> FilesDo:
        with get_session() as session:
            stmt = select(Files).where(
                Files.file_id == file_id,
            )
            result = to_do(FilesDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
        return result

    @override
    def delete_file(self, file_id: int) -> bool:
        with get_session() as session:
            stmt = update(Files).where(
                Files.file_id == file_id,
            ).values(
                is_deleted=Bool.TRUE,
            )
            result = session.execute(stmt)
            session.commit()
        rowcount = cast(int, result.rowcount)
        return rowcount > 0

    @override
    def mark_cos_cleanup_complete(self, file_id: int) -> bool:
        with get_session() as session:
            now = dt.datetime.now(dt.UTC)
            stmt = update(Files).where(
                Files.file_id == file_id,
            ).values(
                cos_cleanup_completed_at=now,
            )
            result = session.execute(stmt)
            session.commit()
        rowcount = cast(int, result.rowcount)
        return rowcount > 0

    @override
    def get_files(self,
                  user_id: int = ...,
                  is_public: int = ...,
                  cos_cleanup_completed_at_null: bool = ...,
                  is_deleted: int = ...,
                  created_at_desc: bool = ...,
                  skip: int = 0,
                  limit: int = 100,
                  ) -> list[FilesDo]:
        """
        支持三种查询方式：
        1. select * from files where is_deleted = 0|1 and cos_cleanup_completed_at is|not null
        2. select * from files where is_deleted = 0|1 order by created_at asc|desc
        3. select * from files where user_id = 1 and is_public = 0|1 and is_deleted = 0|1 order by created_at asc|desc
        """

        # 匹配索引
        indices_required_field = (
            ('is_deleted', 'cos_cleanup_completed_at_null'),
            ('is_deleted', 'created_at_desc'),
            ('user_id', 'is_public', 'is_deleted', 'created_at_desc'),
        )
        indices_actual_params = {
            'user_id': user_id,
            'is_public': is_public,
            'cos_cleanup_completed_at_null': cos_cleanup_completed_at_null,
            'is_deleted': is_deleted,
            'created_at_desc': created_at_desc,
        }
        valid_index = get_valid_index(indices_required_field, indices_actual_params)
        if valid_index is None:
            errmsg = get_invalid_index_msg(indices_required_field, indices_actual_params)
            raise AIPackException(StatusCode.INDEX_NOT_VALID, message=errmsg)

        # 执行查询
        with get_session() as session:
            stmt = select(Files)
            for field in valid_index:
                if field == 'user_id' and user_id is not ...:
                    stmt = stmt.where(Files.user_id == user_id)
                elif field == 'is_public' and is_public is not ...:
                    stmt = stmt.where(Files.is_public == is_public)
                elif field == 'cos_cleanup_completed_at_null' and cos_cleanup_completed_at_null is not ...:
                    stmt = stmt.where(Files.cos_cleanup_completed_at.is_(
                        None) if cos_cleanup_completed_at_null else Files.cos_cleanup_completed_at.isnot(None))
                elif field == 'is_deleted' and is_deleted is not ...:
                    stmt = stmt.where(Files.is_deleted == is_deleted)
                elif field == 'created_at_desc' and created_at_desc is not ...:
                    stmt = stmt.order_by(Files.created_at.desc())
                else:
                    if field in valid_index:
                        continue
                    else:
                        raise AIPackException(StatusCode.INDEX_NOT_VALID,
                                              message=f"未知的合法索引列: {field}。可能是由于列名所需的参数名称拼写错误。")
            stmt = stmt.offset(skip).limit(limit)
            result = to_do_list(FilesDo, list(session.execute(stmt).scalars().all()))
            session.commit()
        return result

    # Archive Table
    @override
    def create_archive(self, user_id: int, ai_name: str, request_id: str, filename: str,
                       filepath: str) -> ArchivesDo:
        with get_session() as session:
            now = dt.datetime.now(dt.UTC)
            stmt = insert(Archives).values(
                user_id=user_id,
                ai_name=ai_name,
                request_id=request_id,
                file_name=filename,
                file_path=filepath,
                created_at=now,
                is_deleted=Bool.FALSE,
            ).returning(Archives)
            archive = to_do(ArchivesDo, session.execute(stmt).scalar_one_or_none())
            session.commit()

            return archive

    @override
    def get_archive_by_id(self, archive_id: int) -> ArchivesDo:
        with get_session() as session:
            stmt = select(Archives).where(Archives.archive_id == archive_id)
            archive = to_do(ArchivesDo, session.execute(stmt).scalar_one_or_none())
            return archive

    @override
    def get_archives(self, user_id: int = ..., ai_name: str = ..., request_id: str = ..., is_deleted: int = ...,
                     created_at_desc: bool = ..., skip: int = 0, limit: int = 100) -> list[ArchivesDo]:
        """
        支持四种查询方式：
        1. select * from archives where is_deleted = 0|1 order by created_at asc|desc
        2. select * from archives where user_id = 1 and request_id = 0|1 order by created_at asc|desc
        3. select * from archives where user_id = 1 and is_deleted = 0|1 order by created_at asc|desc
        4. select * from archives where user_id = 1 and ai_name = 'ai_name' and is_deleted = 0|1 order by created_at asc|desc
        """
        indices_required_field = (
            ('is_deleted', 'created_at_desc'),
            ('user_id', 'request_id', 'created_at_desc'),
            ('user_id', 'is_deleted', 'created_at_desc'),
            ('user_id', 'ai_name', 'is_deleted', 'created_at_desc'),
        )
        indices_actual_params = {
            'user_id': user_id,
            'ai_name': ai_name,
            'request_id': request_id,
            'is_deleted': is_deleted,
            'created_at_desc': created_at_desc,
        }
        valid_index = get_valid_index(indices=indices_required_field, kwargs=indices_actual_params)
        if valid_index is None:
            err_msg = get_invalid_index_msg(indices=indices_required_field, kwargs=indices_actual_params)
            raise AIPackException(StatusCode.INDEX_NOT_VALID, message=err_msg)

        with get_session() as session:
            stmt = select(Archives)
            for field in valid_index:
                if field == 'user_id' and user_id is not ...:
                    stmt = stmt.where(Archives.user_id == user_id)
                elif field == 'ai_name' and ai_name is not ...:
                    stmt = stmt.where(Archives.ai_name == ai_name)
                elif field == 'request_id' and request_id is not ...:
                    stmt = stmt.where(Archives.request_id == request_id)
                elif field == 'is_deleted' and is_deleted is not ...:
                    stmt = stmt.where(Archives.is_deleted == is_deleted)
                elif field == 'created_at_desc' and created_at_desc is not ...:
                    stmt = stmt.order_by(
                        Archives.created_at.desc() if created_at_desc else Archives.created_at.asc()
                    )
                else:
                    if field in valid_index:
                        continue
                    else:
                        raise AIPackException(StatusCode.INDEX_NOT_VALID,
                                              message=f"未知的合法索引列: {field}。可能是由于列名所需的参数名称拼写错误。")
            stmt = stmt.offset(skip).limit(limit)
            result = to_do_list(ArchivesDo, list(session.execute(stmt).scalars().all()))
            session.commit()
        return result

    # Result Table
    @override
    def create_result(self, user_id: int, ai_name: str, request_id: str, filename: str,
                      filepath: str) -> ResultsDo:
        with get_session() as session:
            stmt = insert(Results).values(
                user_id=user_id,
                ai_name=ai_name,
                request_id=request_id,
                file_name=filename,
                file_path=filepath,
            ).returning(Results)
            result = to_do(ResultsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def get_result_by_id(self, result_id: int) -> ResultsDo:
        with get_session() as session:
            stmt = select(Results).where(Results.result_id == result_id)
            result = to_do(ResultsDo, session.execute(stmt).scalar_one_or_none())
            return result

    @override
    def get_results(self,
                    user_id: int = ...,
                    ai_name: str = ...,
                    request_id: str = ...,
                    is_deleted: int = ...,
                    created_at_desc: bool = ...,
                    skip: int = 0,
                    limit: int = 100,
                    ) -> list[ResultsDo]:
        """
        支持四种查询方式：
        1. select * from results where is_deleted = 0|1 order by created_at asc|desc
        2. select * from results where user_id = 1 and request_id = 0|1 order by created_at asc|desc
        3. select * from results where user_id = 1 and is_deleted = 0|1 order by created_at asc|desc
        4. select * from results where user_id = 1 and ai_name = 'ai_name' and is_deleted = 0|1 order by created_at asc|desc
        """
        indices_required_field = (
            ('is_deleted', 'created_at_desc'),
            ('user_id', 'request_id', 'created_at_desc'),
            ('user_id', 'is_deleted', 'created_at_desc'),
            ('user_id', 'ai_name', 'is_deleted', 'created_at_desc'),
        )
        indices_actual_params = {
            'user_id': user_id,
            'ai_name': ai_name,
            'request_id': request_id,
            'is_deleted': is_deleted,
            'created_at_desc': created_at_desc,
        }
        valid_index = get_valid_index(indices=indices_required_field, kwargs=indices_actual_params)
        if valid_index is None:
            err_msg = get_invalid_index_msg(indices=indices_required_field, kwargs=indices_actual_params)
            raise AIPackException(StatusCode.INDEX_NOT_VALID, message=err_msg)

        with get_session() as session:
            stmt = select(Results)
            for field in valid_index:
                if field == 'user_id' and user_id is not ...:
                    stmt = stmt.where(Results.user_id == user_id)
                elif field == 'ai_name' and ai_name is not ...:
                    stmt = stmt.where(Results.ai_name == ai_name)
                elif field == 'request_id' and request_id is not ...:
                    stmt = stmt.where(Results.request_id == request_id)
                elif field == 'is_deleted' and is_deleted is not ...:
                    stmt = stmt.where(Results.is_deleted == is_deleted)
                elif field == 'created_at_desc' and created_at_desc is not ...:
                    stmt = stmt.order_by(
                        Results.created_at.desc() if created_at_desc else Results.created_at.asc()
                    )
                else:
                    if field in valid_index:
                        continue
                    else:
                        raise AIPackException(StatusCode.INDEX_NOT_VALID,
                                              message=f"未知的合法索引列: {field}。可能是由于列名所需的参数名称拼写错误。")
            stmt = stmt.offset(skip).limit(limit)
            result = to_do_list(ResultsDo, list(session.execute(stmt).scalars().all()))
            session.commit()
        return result

    # Request Table
    @override
    def create_request(self, user_id: int, request_id: str, status: int, begin: BaseModel, begin_ai_name: str,
                       root: str, parent: str) -> RequestsDo:
        begin_str = begin.model_dump_json(ensure_ascii=False)
        is_root = Bool.TRUE if request_id == root else Bool.FALSE
        with get_session() as session:
            now = dt.datetime.now(dt.UTC)
            stmt = insert(Requests).values(
                request_id=request_id,
                user_id=user_id,
                status=status,
                begin=begin_str,
                begin_ainame=begin_ai_name,
                created_at=now,
                completed_at=None,
                errors=None,
                is_deleted=Bool.FALSE,
                is_root=is_root,
                root=root,
                parent=parent,
            ).returning(Requests)
            result = to_do(RequestsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def get_request_by_id(self, db_id: int) -> RequestsDo:
        with get_session() as session:
            stmt = select(Requests).where(Requests.id == db_id)
            result = to_do(RequestsDo, session.execute(stmt).scalar_one_or_none())
            return result

    @override
    def get_requests(self,
                     user_id: int = ...,
                     begin_ai_name: str = ...,
                     is_deleted: int = ...,
                     is_root: int = ...,
                     root: str = ...,
                     parent: str = ...,
                     request_id: str = ...,
                     status: int = ...,
                     created_at_desc: bool = ...,
                     skip: int = 0,
                     limit: int = 100, ) -> list[RequestsDo]:
        """
        支持四种查询方式：
        1. select * from requests where user_id = 1 and is_root = 0 and begin_ainame = 'xxxxx' and is_deleted = 0|1 order by created_at asc|desc
        2. select * from requests where user_id = 1 and request_id = 0|1 order by created_at asc|desc
        3. select * from requests where user_id = 1 and is_deleted = 0|1 order by created_at asc|desc
        4. select * from requests where user_id = 1 and root = 'xxxxx' and is_deleted = 0|1 order by created_at asc|desc
        """
        indices_required_field = (
            ('user_id', 'is_root', 'begin_ai_name', 'is_deleted', 'created_at_desc'),
            ('user_id', 'request_id', 'created_at_desc'),
            ('user_id', 'is_root', 'is_deleted', 'created_at_desc'),
            ('user_id', 'root', 'is_deleted', 'created_at_desc'),
        )
        indices_actual_params = {
            'user_id': user_id,
            'begin_ai_name': begin_ai_name,
            'is_deleted': is_deleted,
            'is_root': is_root,
            'root': root,
            'parent': parent,
            'request_id': request_id,
            'status': status,
            'created_at_desc': created_at_desc,
        }
        valid_index = get_valid_index(indices=indices_required_field, kwargs=indices_actual_params)
        if valid_index is None:
            err_msg = get_invalid_index_msg(indices=indices_required_field, kwargs=indices_actual_params)
            raise AIPackException(StatusCode.INDEX_NOT_VALID, message=err_msg)

        with get_session() as session:
            stmt = select(Requests)
            for field in valid_index:
                if field == 'user_id' and user_id is not ...:
                    stmt = stmt.where(Requests.user_id == user_id)
                elif field == 'begin_ai_name' and begin_ai_name is not ...:
                    stmt = stmt.where(Requests.begin_ainame == begin_ai_name)
                elif field == 'is_deleted' and is_deleted is not ...:
                    stmt = stmt.where(Requests.is_deleted == is_deleted)
                elif field == 'is_root' and is_root is not ...:
                    stmt = stmt.where(Requests.is_root == is_root)
                elif field == 'root' and root is not ...:
                    stmt = stmt.where(Requests.root == root)
                elif field == 'parent' and parent is not ...:
                    stmt = stmt.where(Requests.parent == parent)
                elif field == 'request_id' and request_id is not ...:
                    stmt = stmt.where(Requests.request_id == request_id)
                elif field == 'status' and status is not ...:
                    stmt = stmt.where(Requests.status == status)
                elif field == 'created_at_desc' and created_at_desc is not ...:
                    stmt = stmt.order_by(
                        Requests.created_at.desc() if created_at_desc else Requests.created_at.asc()
                    )
                else:
                    if field in valid_index:
                        continue
                    else:
                        raise AIPackException(StatusCode.INDEX_NOT_VALID,
                                              message=f"未知的合法索引列: {field}。可能是由于列名所需的参数名称拼写错误。")
            stmt = stmt.offset(skip).limit(limit)
            result = to_do_list(RequestsDo, list(session.execute(stmt).scalars().all()))
            session.commit()
        return result

    @override
    def update_request_status_and_completed_at(self, db_id: int, status: int, errors: str | None = None) -> RequestsDo:
        values: dict[str, Any] = {
            'status': status,
        }

        # 仅终态才写 completed_at，避免 RUNNING 时被错误写入完成时间
        if status in (RequestStatus.COMPLETED, RequestStatus.FAILED, RequestStatus.CANCELLED):
            values['completed_at'] = dt.datetime.now(dt.UTC)

        # 显式传入 errors 才更新；成功时清空，避免重试成功后残留旧错误
        if errors is not None:
            values['errors'] = errors
        elif status == RequestStatus.COMPLETED:
            values['errors'] = None

        with get_session() as session:
            stmt = update(Requests).where(Requests.id == db_id).values(**values).returning(Requests)
            result = to_do(RequestsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    # Upload Table
    @override
    def create_upload(self, upload_path: str, user_id: int, origin_name: str, is_public: int) -> UploadsDo:
        with get_session() as session:
            now = dt.datetime.now()
            stmt = insert(Uploads).values(
                upload_path=upload_path,
                user_id=user_id,
                is_public=is_public,
                origin_name=origin_name,
                created_at=now,
                status=UploadStatus.UPLOADING,
            ).returning(Uploads)
            result = to_do(UploadsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def get_upload_by_id(self, db_id: int) -> UploadsDo:
        with get_session() as session:
            stmt = select(Uploads).where(Uploads.id == db_id)
            result = to_do(UploadsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def get_upload_by_path(self, upload_path: str) -> UploadsDo:
        with get_session() as session:
            stmt = select(Uploads).where(Uploads.upload_path == upload_path)
            result = to_do(UploadsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def update_status_by_id(self, db_id: int, status: int) -> UploadsDo:
        with get_session() as session:
            stmt = update(Uploads).where(Uploads.id == db_id).values(
                status=status,
            ).returning(Uploads)
            result = to_do(UploadsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result

    @override
    def update_status_by_path(self, upload_path: str, status: int) -> UploadsDo:
        with get_session() as session:
            stmt = update(Uploads).where(Uploads.upload_path == upload_path).values(
                status=status,
            ).returning(Uploads)
            result = to_do(UploadsDo, session.execute(stmt).scalar_one_or_none())
            session.commit()
            return result


mysql_db_storage_helper = MySqlDbStorageHelper()


class MysqlDbStorageHelperBuilder(BaseDbStorageHelperBuilder):

    @override
    def name(self) -> str:
        return "mysql"

    @override
    def create(self, **kwargs) -> MySqlDbStorageHelper:
        init_mysql_engine(
            host=kwargs["host"],
            port=int(kwargs["port"]),
            user=kwargs["user"],
            password=kwargs["password"],
            db=kwargs["db"],
            pool_pre_ping=bool(kwargs.get("pool_pre_ping", True)),
        )
        return mysql_db_storage_helper
