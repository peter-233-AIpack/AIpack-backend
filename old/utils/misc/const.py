# 时间单位转换
from typing import TypeVar
from pydantic import BaseModel

SECOND_SEC = 1
MINUTE_SEC = 60 * SECOND_SEC
HOUR_SEC = 60 * MINUTE_SEC
DAY_SEC = 24 * HOUR_SEC

# HTTP方法字符串
HTTP_METHOD_GET = 'GET'
HTTP_METHOD_POST = 'POST'
HTTP_METHOD_PUT = 'PUT'
HTTP_METHOD_DELETE = 'DELETE'
HTTP_METHOD_HEAD = 'HEAD'

# 文件大小单位转换
BYTE = 1
KB = 1024 * BYTE
MB = 1024 * KB
GB = 1024 * MB

# 字符串相关
EMPTY_STR = ''

# 类型相关
## ai状态相关
OverallStateT = TypeVar('OverallStateT', bound=BaseModel)
InputStateT = TypeVar('InputStateT', bound=BaseModel)
OutputStateT = TypeVar('OutputStateT', bound=BaseModel)
ContextT = TypeVar('ContextT', bound=BaseModel)
TypeDictT = TypeVar('TypeDictT')  # bound by TypedDict

## 数据库相关
UserDBSchemaT = TypeVar('UserDBSchemaT')
FileDBSchemaT = TypeVar('FileDBSchemaT')
ArchiveDBSchemaT = TypeVar('ArchiveDBSchemaT')
ResultDBSchemaT = TypeVar('ResultDBSchemaT')
RequestDBSchemaT = TypeVar('RequestDBSchemaT')
UploadDBSchemaT = TypeVar('UploadDBSchemaT')

## 其他
DoT = TypeVar('DoT', bound=BaseModel)
