import logging
import traceback
from abc import ABC, abstractmethod
from typing import Annotated, Generic, TypedDict, cast, Any, Literal

from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import StateSnapshot
from matplotlib import image as mpimg, pyplot as plt
from opentelemetry import trace
from pydantic import BaseModel, Field

from utils.cos_storage.base_cos_storage_helper import CosStorageType
from utils.cos_storage.cos_storage_helper_provider import CosStorageHelperProvider
from utils.db_storage.base_db_storage_helper import RequestStatus
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.log.setup import LogHelper
from utils.local_storage.base_local_storage_helper import LocalStorageType
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.const import OutputStateT, InputStateT, OverallStateT
from utils.misc.exceptions import (
    AIPackException,
    StatusCode,
    resolve_status_log_level,
    should_include_traceback,
)
from utils.misc.msic import get_uuid
from utils.misc.settings import settings

LOCAL_STORAGE_HELPER_TYPE = "v1"
DB_STORAGE_HELPER_TYPE = "mysql"
COS_STORAGE_HELPER_TYPE = "tencent"

logger = LogHelper.get_logger(__name__)
tracer = trace.get_tracer(__name__)


def _truncate_errors(s: str, max_len: int = 2000) -> str:
    return s if len(s) <= max_len else s[:max_len]


def _build_request_errors(exc: Exception) -> str:
    if isinstance(exc, AIPackException):
        base = f"{exc.code} {exc.status_code.name}: {exc.message}"
        if should_include_traceback(exc.status_code):
            tb = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            return _truncate_errors(base + "\n" + tb)
        return _truncate_errors(base)

    base = f"{type(exc).__name__}: {str(exc)}"
    tb = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    return _truncate_errors(base + "\n" + tb)


def _build_background_log_extra(
        context: "BaseContext",
        exc: Exception,
        exception_domain: str,
) -> dict[str, Any]:
    fields = {
        "request_id": context.request_id,
        "user_id": context.user_id,
        "ai_name": context.ai_name,
        "exception_type": type(exc).__name__,
        "exception_message": str(exc),
        "exception_domain": exception_domain,
    }
    if isinstance(exc, AIPackException):
        fields["error_code"] = exc.status_code.name
        fields["status_code"] = exc.code
        fields["error_data"] = exc.data
    return fields


def _log_invoke_exception(context: "BaseContext", exc: Exception) -> None:
    if isinstance(exc, AIPackException):
        log_level = resolve_status_log_level(exc.status_code)
        logger.log(
            log_level,
            "Background agent task failed",
            extra=_build_background_log_extra(context, exc, exception_domain="utils"),
            exc_info=(type(exc), exc, exc.__traceback__) if should_include_traceback(exc.status_code) else None,
        )
        return

    logger.error(
        "Background agent task failed",
        extra=_build_background_log_extra(context, exc, exception_domain="unexpected"),
        exc_info=(type(exc), exc, exc.__traceback__),
    )


class RunnableConfigConfigurable(TypedDict, total=False):
    """
    RunnableConfigConfigurable 定义了可配置的 RunnableConfig 参数
    """
    # 线程ID，用于状态管理
    thread_id: Annotated[str, ...]

    # 检查点ID，用于状态管理
    checkpoint_id: Annotated[str, ...]

    # 检查点命名空间，用于状态管理
    checkpoint_ns: Annotated[str, ...]


class BaseContext(BaseModel):
    """
    基础上下文定义
    """
    root: Annotated[str, ...] = Field(default=None, description="根Thread ID，用于状态管理")
    parent: Annotated[str, ...] = Field(default=None, description="父Thread ID，用于状态管理")
    request_id: Annotated[str, ...] = Field(default=..., description="Thread ID，用于状态管理")
    user_id: Annotated[int, ...] = Field(default=None, description="用户ID，用于状态管理")
    ai_name: Annotated[str, ...] = Field(default=None, description="AI名称，用于状态管理")
    state_version: Annotated[str, ...] = Field(default="1.0.0", description="状态版本，用于状态管理")


class BaseAgent(ABC, Generic[OverallStateT, InputStateT, OutputStateT]):

    def __init__(self):
        self.agent = self.build()

    @abstractmethod
    def name(self) -> str:
        """
        获取Agent名称，应当是唯一的
        Returns:
            str: Agent名称
        """
        pass

    @abstractmethod
    def build(self) -> CompiledStateGraph[OverallStateT, BaseContext, InputStateT, OutputStateT]:
        """
        构建Agent
        Returns:
            CompiledStateGraph[OverallStateT, BaseContext, InputStateT, OutputStateT]: 编译后的状态图
        """
        pass

    @abstractmethod
    def _state_to_output(self,
                         state: OutputStateT,
                         context: BaseContext,
                         config: RunnableConfig,
                         configurable: RunnableConfigConfigurable) -> dict[str, str]:
        """
        将状态转换为输出字典

        Args:
            state: 输出状态
            context: 运行上下文
            config: RunnableConfig
            configurable: RunnableConfigConfigurable

        Returns:
            dict[str, str]: 输出字典，键为输出文件名，值为临时文件名
        """
        pass

    @abstractmethod
    def _dict_to_schema(self,
                        state_dict: dict[str, Any],
                        state_type: Literal[
                            'overall', 'input', 'output'
                        ]) -> OverallStateT | InputStateT | OutputStateT:
        """
        将状态字典转换为对应状态类型的实例

        Args:
            state_dict: 状态字典
            state_type: 状态类型，必须为 'overall', 'input', 'output' 之一

        Returns:
            OverallStateT | InputStateT | OutputStateT: 对应状态类型的实例
        """
        pass

    def invoke(self,
               state: InputStateT,
               context: BaseContext,
               config: RunnableConfig,
               configurable: RunnableConfigConfigurable,
               raise_exceptions: bool = False,
               ) -> tuple[OutputStateT, BaseContext, RunnableConfig, RunnableConfigConfigurable] | None:
        """
        执行Agent调用

        Args:
            state: 输入状态
            context: 运行上下文
            config: RunnableConfig
            configurable: RunnableConfigConfigurable
            raise_exceptions: 是否抛出异常，默认False

        Returns:
            tuple[OutputStateT, BaseContext, RunnableConfig, RunnableConfigConfigurable]: 输出状态、上下文、RunnableConfig、RunnableConfigConfigurable

        """
        try:
            with tracer.start_as_current_span(self.name()) as span:
                if self.agent is None:
                    err = AIPackException(
                        StatusCode.AGENT_NOT_INITIALIZED,
                        message="Agent is not built. Please call super().__init__ in your __init__ first.",
                    )
                    raise err

                if context.request_id != configurable['thread_id']:
                    err = AIPackException(
                        StatusCode.PARAMS_INVALID,
                        message="context.request_id must be equal to configurable.thread_id",
                    )
                    raise err

                user_id = context.user_id
                request_id = context.request_id

                local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)
                db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
                cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)

                # 在数据库开启事务
                req = db_helper.create_request(
                    user_id, request_id, RequestStatus.RUNNING, state,
                    self.name(), context.root, context.parent,
                )
                try:
                    # 补充配置
                    if configurable.get('thread_id', ...) is ...:
                        configurable['thread_id'] = get_uuid()
                    if configurable.get('checkpoint_id', ...) is not ...:
                        state = None
                    configurable_dict = cast(dict[str, str], cast(object, configurable))
                    config['configurable'] = configurable_dict

                    # 执行代理调用
                    output_state_dict = self.agent.invoke(
                        input=state,
                        config=config,
                        context=context,
                        durability='sync',
                    )
                    output_state = self._dict_to_schema(output_state_dict, 'output')

                    # 存储输出结果到COS和数据库
                    logger.info(f"output_state_dict: {output_state_dict}")
                    output_dict = self._state_to_output(output_state, context, config, configurable)
                    for cos_filename, tmp_filename in output_dict.items():
                        # 从临时存储中读取数据并上传到COS
                        local_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_filename)
                        cos_helper.store(CosStorageType.RESULT, user_id, self.name(),
                                         cos_filename, data_local_path=local_path)

                        # 存储结果到数据库
                        result = db_helper.create_result(
                            user_id, self.name(), request_id, cos_filename, cos_filename,
                        )

                        # 从临时存储中删除数据
                        local_helper.delete(LocalStorageType.TMP, tmp_filename)
                    logger.info(f"output_dict: {output_dict}")
                    db_helper.update_request_status_and_completed_at(req.id, RequestStatus.COMPLETED)
                except Exception as exc:
                    db_helper.update_request_status_and_completed_at(
                        req.id,
                        RequestStatus.FAILED,
                        errors=_build_request_errors(exc),
                    )
                    raise

                return output_state, context, config, configurable
        except Exception as exc:
            if raise_exceptions:
                raise

            _log_invoke_exception(context, exc)
            return None

    def graph(self) -> None:
        """
        绘制Agent状态图，存储到tmp_root/graph.jpg
        """
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        tmp_root = settings.paths.tmp_root
        mermaid_code = self.agent.get_graph(xray=True).draw_mermaid_png()
        with open(f"{tmp_root}/graph.jpg", "wb") as f:
            f.write(mermaid_code)
        img = mpimg.imread(f"{tmp_root}/graph.jpg")
        plt.figure(figsize=(10, 8), dpi=1000)
        plt.imshow(img)
        plt.axis('off')
        plt.show()

    def history(self, configurable: RunnableConfigConfigurable) -> list:
        """
        获取Agent状态历史记录

        Args:
            configurable: RunnableConfigConfigurable

        Returns:
            list: 状态历史记录列表
        """
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        config = RunnableConfig(
            configurable={
                "thread_id": configurable['thread_id'],
                "checkpoint_id": configurable['checkpoint_id'],
                "checkpoint_ns": configurable['checkpoint_ns'],
            }
        )
        res = self.agent.get_state_history(config)
        return list(res)

    def state(self, configurable: RunnableConfigConfigurable) -> StateSnapshot:
        """
        获取Agent某一个状态

        Args:
            configurable: RunnableConfigConfigurable

        Returns:
            StateSnapshot: 状态快照

        """
        config = RunnableConfig(
            configurable=cast(dict[str, Any], cast(object, configurable)),
        )
        res = self.agent.get_state(config)
        return res
