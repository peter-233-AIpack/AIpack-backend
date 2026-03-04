from abc import ABC, abstractmethod
from typing import Annotated, Generic, TypedDict, cast, Any, Literal

from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import StateSnapshot
from matplotlib import image as mpimg, pyplot as plt
from pydantic import BaseModel, Field

from utils.const import OverallStateT, OutputStateT, InputStateT
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper, RequestStatus
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import safe_remove_local, settings, get_uuid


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
               configurable: RunnableConfigConfigurable
               ) -> tuple[OutputStateT, BaseContext, RunnableConfig, RunnableConfigConfigurable]:
        """
        执行Agent调用

        Args:
            state: 输入状态
            context: 运行上下文
            config: RunnableConfig
            configurable: RunnableConfigConfigurable

        Returns:
            tuple[OutputStateT, BaseContext, RunnableConfig, RunnableConfigConfigurable]: 输出状态、上下文、RunnableConfig、RunnableConfigConfigurable

        """
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        if context.request_id != configurable['thread_id']:
            raise ValueError("context.request_id must be equal to configurable.thread_id")

        user_id = context.user_id
        request_id = context.request_id

        db_helper = DBStorageHelper()
        local_helper = LocalStorageHelper()
        cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)

        # 在数据库开启事务
        req = db_helper.create_request(
            user_id, request_id, RequestStatus.RUNNING.value, state,
            self.name(), context.root, context.parent,
        )
        try:
            # 补充配置
            if configurable.get('thread_id', ...) is ...:
                configurable['thread_id'] = get_uuid()
                local_helper.log(request_id, f"thread_id: {configurable['thread_id']}")
            if configurable.get('checkpoint_id', ...) is not ...:
                state = None
            configurable_dict = cast(dict[str, str], configurable)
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
            output_dict = self._state_to_output(output_state, context, config, configurable)
            for cos_filename, tmp_filename in output_dict.items():
                local_helper.log(request_id, f"begin store result: {cos_filename}")

                # 从临时存储中读取数据并上传到COS
                local_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_filename)
                cos_helper.store(CosStorageType.RESULT, user_id, self.name(),
                                 cos_filename, data_local_path=local_path)
                local_helper.log(request_id, f"store cos file success: {cos_filename}")

                # 存储结果到数据库
                result = db_helper.create_result(
                    user_id, self.name(), request_id, cos_filename, cos_filename,
                )
                local_helper.log(request_id, f"store result in db success: id={result.result_id}")

                # 从临时存储中删除数据
                safe_remove_local(settings.tmp_root, local_path)
                local_helper.log(request_id, f"remove local file success: {local_path}")
            db_helper.update_request_status(req.id, RequestStatus.COMPLETED.value)
        except Exception as e:
            local_helper.log(request_id, f"Agent {self.name()} failed with exception: {e}")
            db_helper.update_request_status(req.id, RequestStatus.FAILED.value)
            raise e

        return output_state, context, config, configurable

    def graph(self) -> None:
        """
        绘制Agent状态图，存储到tmp_root/graph.jpg
        """
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        tmp_root = settings.tmp_root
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
            configurable=cast(dict[str, Any], configurable),
        )
        res = self.agent.get_state(config)
        return res
