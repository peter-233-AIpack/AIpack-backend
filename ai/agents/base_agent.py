from abc import ABC, abstractmethod
from typing import Any, TypedDict, Annotated

from langgraph.graph.state import CompiledStateGraph

from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper, RequestStatus
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import agent_invoke, agent_graph, agent_history, safe_remove_local, settings

tmp_root = settings.tmp_root

class BaseState(TypedDict):
    """
    基础状态定义
    """
    _global_request_id: Annotated[str, ...]
    _global_user_id: Annotated[int, ...]
    _global_ai_name: Annotated[str, ...]

class BaseAgent(ABC):

    def __init__(self):
        self.agent = self.build()

    @abstractmethod
    def name(self) -> str:
        """
        获取Agent名称，应当是唯一的
        :return: Agent名称
        """
        pass

    @abstractmethod
    def build(self) -> CompiledStateGraph:
        """
        构建Agent
        :return: 编译后的状态图
        """
        pass

    def invoke(self, state: BaseState, config: dict = None) -> tuple[BaseState, dict]:
        """
        运行Agent
        :param state: 输入状态
        :param config: 配置参数

        :return: 输出状态, 配置参数
        """
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        userid = state['_global_user_id']
        requestid = state['_global_request_id']
        db_helper = DBStorageHelper()
        local_helper = LocalStorageHelper()
        cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
        req = db_helper.create_request(userid, requestid, RequestStatus.RUNNING.value, state, self.name())
        try:
            res, _conf = agent_invoke(self.agent, state, config=config)
            output_dict = self.state_to_output(res, _conf)
            for key, tmp_filename in output_dict.items():
                cos_filename = key

                local_helper.log(requestid, f"begin store result: {key}")
                local_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_filename)
                cos_helper.store(CosStorageType.RESULT, userid, self.name(),
                                 cos_filename, data_local_path=local_path)
                local_helper.log(requestid, f"store cos file success: {cos_filename}")
                result = db_helper.create_result(
                    userid, self.name(), requestid, cos_filename, cos_filename,
                )
                local_helper.log(requestid, f"store result in db success: id={result.result_id}")

                safe_remove_local(tmp_root, local_path)

                local_helper.log(requestid, f"remove local file success: {local_path}")
            db_helper.update_request_status(req.id, RequestStatus.COMPLETED.value)
        except Exception as e:
            local_helper.log(requestid, f"Agent {self.name()} failed with exception: {e}")
            db_helper.update_request_status(req.id, RequestStatus.FAILED.value)
            raise e

        return res, _conf


    def graph(self) -> None:
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        agent_graph(self.agent)


    def history(self, config: dict = None) -> list:
        if self.agent is None:
            raise ValueError("Agent is not built. Please call super().__init__ in your __init__ first.")

        return agent_history(self.agent, config=config)


    @abstractmethod
    def state_to_output(self, state: dict, config: dict = None) -> dict[str, str]:
        """
        将状态转换为最终结果输出
        :param state: 输入状态
        :param config: 配置参数
        :return: 输出结果, key为输出结果的键名, value为存储在本地tmp的文件名
        """
        pass
