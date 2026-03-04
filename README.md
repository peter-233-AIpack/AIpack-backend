# 1. 存储设计

## 1.1 本地文件夹存储设置

| 存储名称           | 功能      | 说明                | 文件命名方式           | 
|----------------|---------|-------------------|------------------|
| tmp_local_root | 服务器本地缓存 | 按照ai_name进行划分     | ai-name/uuid.tmp |
| log_local_root | 日志本地缓存  | 所有日志在一个文件中，每天一个文件 | yyyyMMdd.log     |

## 1.2 COS存储设置

| 存储名称             | 功能        | 说明                                         | 文件命名方式                                   | 
|------------------|-----------|--------------------------------------------|------------------------------------------|
| log_cos_root     | 日志cos缓存   | 所有日志在一个文件中，从本地日志来，每天上传一次                   | yyyyMMdd-{type}.log                      |
| result_cos_root  | 用户数据cos缓存 | 先user_id，然后再按照ai_name进行划分。这个只保存用户每次的结果     | user_id/ai_name/requestid-fixname.suffix |
| archive_cos_root | 中间数据cos缓存 | 先user_id，然后再按照ai_name进行划分。这个只保存运行中间需要存档的数据 | user_id/ai_name/requestid-fixname.suffix |
| direct_cos_root  | 公共数据访问    | 所有数据都可以直接访问                                | uuid.suffix                              |
| private_cos_root | 私有数据访问    | user_id划分，保存用户私有数据，例如输入数据                  | user_id/uuid.suffix                      |

## 1.3 MySQL数据库设计

### 1.3.1 saver

应该有2个表，writes和checkpoints，由langgraph进行管理

#### 1.3.2 user

| field_name      | field_type     | description        |
|-----------------|----------------|--------------------|
| `user_id`       | `int64`        | 用户ID，从10000开始      |
| `username`      | `VARCHAR(255)` | 用户名                |
| `email`         | `VARCHAR(255)` | 用户邮箱               |
| `gender`        | `TINYINT`      | 用户的性别，0-未知，1-男，2-女 |
| `password_hash` | `VARCHAR(255)` | Hash后的密码           |
| `created_at`    | `datetime`     | 用户注册时间             |
| `is_deleted`    | `TINYINT`      | 是否删除，0-否，1-是       |

| Index Name       | Index Type    | Fields                     |
|------------------|---------------|----------------------------|
| `PRIMARY`        | `PRIMARY KEY` | `user_id`                  |
| `idx_email`      | `UNIQUE`      | `email`, `is_deleted`      |
| `idx_created_at` | `INDEX`       | `is_deleted`, `created_at` |

#### 1.3.3 files

存储的direct_cos_root和private_cos_root中的文件，都需要在这个数据库中记录。

| field_name                 | field_type     | description          |
|----------------------------|----------------|----------------------|
| `file_id`                  | `int64`        | 文件ID，从10000开始        |
| `user_id`                  | `int64`        | 上传者用户ID              |
| `is_public`                | `TINYINT`      | 是否是公开数据，0-否，1-是      |
| `file_name`                | `VARCHAR(255)` | 上传的文件名               |
| `file_path`                | `VARCHAR(255)` | 实际的文件名               |
| `created_at`               | `datetime`     | 文件上传时间               |
| `is_deleted`               | `TINYINT`      | 是否删除，0-否，1-是         |
| `cos_cleanup_completed_at` | `datetime`     | COS清理完成时间，NULL表示尚未清理 |

| Index Name              | Index Type    | Fields                                             |
|-------------------------|---------------|----------------------------------------------------|
| `PRIMARY`               | `PRIMARY KEY` | `file_id`                                          |
| `idx_user_id_is_public` | `INDEX`       | `user_id`, `is_public`, `is_deleted`, `created_at` |
| `idx_created_at`        | `INDEX`       | `is_deleted`, `created_at`                         |
| `idx_cos_cleanup`       | `INDEX`       | `is_deleted`, `cos_cleanup_completed_at`           |

#### 1.3.4 archives

存储的archive_cos_root中的文件，都需要在这个数据库中记录。

| field_name    | field_type     | description      |
|---------------|----------------|------------------|
| `archive_id`  | `int64`        | 档案ID，从10000开始    |
| `user_id`     | `int64`        | 上传者用户ID          |
| `ai_name`     | `VARCHAR(255)` | 对应的ai名称          |
| `request_id`  | `VARCHAR(255)` | 对应的request_id    |
| `file_name`   | `VARCHAR(255)` | 上传的文件名           |
| `file_path`   | `VARCHAR(255)` | 实际的文件名           |
| `created_at`  | `datetime`     | 文件上传时间           |
| `is_deleted`  | `TINYINT`      | 是否删除，0-否，1-是     |

| Index Name          | Index Type    | Fields                                               |
|---------------------|---------------|------------------------------------------------------|
| `PRIMARY`           | `PRIMARY KEY` | `archive_id`                                         |
| `idx_userid_ainame` | `INDEX`       | `user_id`, `ai_name(30)`, `is_deleted`, `created_at` |
| `idx_userid`        | `INDEX`       | `user_id`, `is_deleted`, `created_at`                |
| `idx_reqid`         | `INDEX`       | `user_id`, `request_id(12)`, `created_at`            |
| `idx_created_at`    | `INDEX`       | `is_deleted`, `created_at`                           |

#### 1.3.5 results

存储的result_cos_root中的文件，都需要在这个数据库中记录。

| field_name    | field_type     | description      |
|---------------|----------------|------------------|
| `result_id`   | `int64`        | 结果ID，从10000开始    |
| `user_id`     | `int64`        | 上传者用户ID          |
| `ai_name`     | `VARCHAR(255)` | 对应的ai名称          |
| `request_id`  | `VARCHAR(255)` | 对应的request_id    |
| `file_name`   | `VARCHAR(255)` | 上传的文件名           |
| `file_path`   | `VARCHAR(255)` | 实际的文件名           |
| `created_at`  | `datetime`     | 文件上传时间           |
| `is_deleted`  | `TINYINT`      | 是否删除，0-否，1-是     |

| Index Name          | Index Type    | Fields                                               |
|---------------------|---------------|------------------------------------------------------|
| `PRIMARY`           | `PRIMARY KEY` | `result_id`                                          |
| `idx_userid_ainame` | `INDEX`       | `user_id`, `ai_name(30)`, `is_deleted`, `created_at` |
| `idx_userid`        | `INDEX`       | `user_id`, `is_deleted`, `created_at`                |
| `idx_reqid`         | `INDEX`       | `user_id`, `request_id(12)`, `created_at`            |
| `idx_created_at`    | `INDEX`       | `is_deleted`, `created_at`                           |

#### 1.3.6 requests

记录用户请求的元数据信息，用于跟踪和管理用户的AI服务请求。

| field_name     | field_type     | description                                                   |
|----------------|----------------|---------------------------------------------------------------|
| `id`           | `int64`        | 记录ID，从10000开始                                                 |
| `request_id`   | `VARCHAR(255)` | 请求ID，唯一标识一次请求                                                 |
| `user_id`      | `int64`        | 用户ID                                                          |
| `status`       | `TINYINT`      | 请求状态：0-pending, 1-running, 2-completed, 3-failed, 4-cancelled |
| `begin`        | `TEXT`         | 请求输入数据，存储JSON格式                                               |
| `begin_ainame` | `VARCHAR(255)` | 请求使用的AI名称                                                     |
| `created_at`   | `datetime`     | 请求创建时间                                                        |
| `completed_at` | `datetime`     | 请求完成时间（可为空）                                                   |
| `is_deleted`   | `TINYINT`      | 是否删除，0-否，1-是                                                  |
| `is_root`      | `TINYINT`      | 是否根请求，0-否，1-是                                                 |
| `parent`       | `VARCHAR(255)` | 父请求request_id                                                 |
| `root`         | `VARCHAR(255)` | 根请求request_id                                                 |

| Index Name       | Index Type    | Fields                                                           |
|------------------|---------------|------------------------------------------------------------------|
| `PRIMARY`        | `PRIMARY KEY` | `id`                                                             |
| `idx_reqid`      | `INDEX`       | `user_id`, `request_id(12)`, `created_at`                        |
| `idx_ainame`     | `INDEX`       | `user_id`, `is_root`, `begin_ainame`, `is_deleted`, `created_at` |
| `idx_root`       | `INDEX`       | `user_id`, `is_root`, `is_deleted`, `created_at`                 |
| `idx_rootsource` | `INDEX`       | `user_id`, `root`, `is_deleted`, `created_at`                    |   

#### 1.3.7 uploads

用于前端文件上传跟踪，记录上传任务的状态和元信息。

| field_name    | field_type     | description                             |
|---------------|----------------|-----------------------------------------|
| `id`          | `int64`        | 上传记录ID，从10000开始                         |
| `upload_path` | `VARCHAR(255)` | 上传后的文件路径                                |
| `user_id`     | `int64`        | 上传者用户ID                                 |
| `is_public`   | `TINYINT`      | 是否公开，0-否，1-是                            |
| `origin_name` | `VARCHAR(255)` | 原始文件名                                   |
| `created_at`  | `datetime`     | 上传创建时间                                  |
| `status`      | `TINYINT`      | 上传状态：0-uploading, 1-completed, 2-failed |

| Index Name        | Index Type    | Fields                            |
|-------------------|---------------|-----------------------------------|
| `PRIMARY`         | `PRIMARY KEY` | `id`                              |
| `idx_upload_path` | `INDEX`       | `upload_path(30)`                 |
| `idx_user_id`     | `INDEX`       | `user_id`, `status`, `created_at` |
| `idx_status`      | `INDEX`       | `status`, `created_at`            |

# 2. 环境变量配置

| Name                       | Type  | Description                                           |
|----------------------------|-------|-------------------------------------------------------|
| `AIPACK_CONF_NAME`         | `str` | select ${VAR}.yml in configs directory as config file |
| `INVITE_CODE`              | `str` | fixed invitation code for user register               |
| `OPENROUTER_SECRET_KEY`    | `str` | `openrouter secret key`                               |
| `TENCENT_CLOUD_SECRET_ID`  | `str` | `tencent cloud secret id`                             |
| `TENCENT_CLOUD_SECRET_KEY` | `str` | `tencent cloud secret key`                            |
| `MYSQL_USER`               | `str` | `mysql user`                                          |
| `MYSQL_HOST`               | `str` | `mysql host`                                          |
| `MYSQL_PORT`               | `int` | `mysql port`                                          |
| `MYSQL_PASSWORD`           | `str` | `mysql password`                                      |
| `MYSQL_DB`                 | `str` | `mysql db`                                            |
| `USER_PW_SECRET_KEY`       | `str` | `user password secret key`                            |
| `JWT_SECRET_KEY`           | `str` | `jwt secret key`                                      |
| `BACKEND_CALLBACK_SECRET`  | `str` | `backend callback secret`                             |



