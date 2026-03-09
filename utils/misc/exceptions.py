from abc import ABC


class AIPackException(Exception, ABC):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


# AI相关
class AgentException(AIPackException):
    pass


# 数据库相关
class DBException(AIPackException):
    pass


class IndexNotValidException(DBException):
    pass


# 服务器相关
class ServerException(AIPackException):
    pass


# 服务相关
class HelperException(AIPackException):
    pass


class HelperNotFound(HelperException):
    pass


class ParamsInvalid(HelperException):
    pass
