from abc import ABC


class AIPackException(Exception, ABC):
    """
    AIPack所有异常的基类
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


# 具体异常
class IndexNotValidException(AIPackException):
    """
    索引无效异常
    """
    pass


class HelperNotFound(AIPackException):
    """
    Helper服务Provider未能找到异常，通常是helper_name没有注册
    """
    pass


class ParamsInvalid(AIPackException):
    """
    参数无效异常
    """
    pass


class CloudServiceFailed(AIPackException):
    """
    云服务调用失败异常
    """
    pass


class AgentNotInitialized(AIPackException):
    """
    Agent未初始化异常
    """
    pass
