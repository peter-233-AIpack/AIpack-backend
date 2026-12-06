-- ----------------------------
-- Table structure for user
-- ----------------------------
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user` (
  `user_id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '用户ID，从10000开始',
  `username` VARCHAR(255) NOT NULL COMMENT '用户名',
  `email` VARCHAR(255) NOT NULL COMMENT '用户邮箱',
  `gender` TINYINT NOT NULL DEFAULT 0 COMMENT '用户的性别，0-未知，1-男，2-女',
  `password_hash` VARCHAR(255) NOT NULL COMMENT 'Hash后的密码',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '用户注册时间',
  `is_deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '是否删除，0-否，1-是',
  `role` TINYINT NOT NULL COMMENT '1-admin 2-client',
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `idx_email` (`email`, `is_deleted`),
  KEY `idx_created_at` (`is_deleted`, `created_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ----------------------------
-- Table structure for files
-- ----------------------------
DROP TABLE IF EXISTS `files`;
CREATE TABLE `files` (
  `file_id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '文件ID，从10000开始',
  `user_id` BIGINT NOT NULL COMMENT '上传者用户ID',
  `is_public` TINYINT NOT NULL DEFAULT 0 COMMENT '是否是公开数据，0-否，1-是',
  `file_name` VARCHAR(255) NOT NULL COMMENT '上传的文件名',
  `file_path` VARCHAR(255) NOT NULL COMMENT '实际的文件名',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '文件上传时间',
  `is_deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '是否删除，0-否，1-是',
  `cos_cleanup_completed_at` DATETIME DEFAULT NULL COMMENT 'COS清理完成时间，NULL表示尚未清理',
  PRIMARY KEY (`file_id`),
  KEY `idx_user_id_is_public` (`user_id`, `is_public`, `is_deleted`, `created_at`),
  KEY `idx_created_at` (`is_deleted`, `created_at`),
  KEY `idx_cos_cleanup` (`is_deleted`, `cos_cleanup_completed_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COMMENT='文件表';

-- ----------------------------
-- Table structure for archives
-- ----------------------------
DROP TABLE IF EXISTS `archives`;
CREATE TABLE `archives` (
  `archive_id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '档案ID，从10000开始',
  `user_id` BIGINT NOT NULL COMMENT '上传者用户ID',
  `ai_name` VARCHAR(255) NOT NULL COMMENT '对应的ai名称',
  `request_id` VARCHAR(255) NOT NULL COMMENT '对应的request_id',
  `file_name` VARCHAR(255) NOT NULL COMMENT '上传的文件名',
  `file_path` VARCHAR(255) NOT NULL COMMENT '实际的文件名',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '文件上传时间',
  `is_deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '是否删除，0-否，1-是',
  PRIMARY KEY (`archive_id`),
  KEY `idx_userid_ainame` (`user_id`, `ai_name(30)`, `is_deleted`, `created_at`),
  KEY `idx_userid` (`user_id`, `is_deleted`, `created_at`),
  KEY `idx_reqid` (`user_id`, `request_id`(12), `created_at`),
  KEY `idx_created_at` (`is_deleted`, `created_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COMMENT='中间数据归档表';

-- ----------------------------
-- Table structure for results
-- ----------------------------
DROP TABLE IF EXISTS `results`;
CREATE TABLE `results` (
  `result_id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '结果ID，从10000开始',
  `user_id` BIGINT NOT NULL COMMENT '上传者用户ID',
  `ai_name` VARCHAR(255) NOT NULL COMMENT '对应的ai名称',
  `request_id` VARCHAR(255) NOT NULL COMMENT '对应的request_id',
  `file_name` VARCHAR(255) NOT NULL COMMENT '上传的文件名',
  `file_path` VARCHAR(255) NOT NULL COMMENT '实际的文件名',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '文件上传时间',
  `is_deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '是否删除，0-否，1-是',
  PRIMARY KEY (`result_id`),
  KEY `idx_userid_ainame` (`user_id`, `ai_name(30)`, `is_deleted`, `created_at`),
  KEY `idx_userid` (`user_id`, `is_deleted`, `created_at`),
  KEY `idx_reqid` (`user_id`, `request_id`(12), `created_at`),
  KEY `idx_created_at` (`is_deleted`, `created_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COMMENT='结果数据表';

-- ----------------------------
-- Table structure for requests
-- ----------------------------
DROP TABLE IF EXISTS `requests`;
CREATE TABLE `requests` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '记录ID，从10000开始',
  `request_id` varchar(255) NOT NULL COMMENT '请求ID，唯一标识一次请求',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `status` tinyint NOT NULL COMMENT '请求状态：0-pending, 1-running, 2-completed, 3-failed, 4-cancelled',
  `begin` text NOT NULL COMMENT '请求输入数据，存储JSON格式',
  `begin_ainame` varchar(255) DEFAULT NULL COMMENT '请求使用的AI名称',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '请求创建时间',
  `completed_at` datetime DEFAULT NULL COMMENT '请求完成时间（可为空）',
  `errors` varchar(2000) DEFAULT NULL COMMENT '失败原因（AIPackException等，最长2000）',
  `is_deleted` tinyint NOT NULL DEFAULT '0' COMMENT '是否删除，0-否，1-是',
  `is_root` tinyint NOT NULL COMMENT '0 - 不是根节点，1 - 是根节点',
  `parent` varchar(255) NOT NULL COMMENT '父请求request_id',
  `root` varchar(255) NOT NULL COMMENT '根请求request_id',
  PRIMARY KEY (`id`),
  KEY `idx_reqid` (`user_id`,`request_id`(12),`created_at`),
  KEY `idx_root` (`user_id`,`is_root`,`is_deleted`,`created_at`),
  KEY `idx_ainame` (`user_id`,`is_root`,`begin_ainame`(30),`is_deleted`,`created_at`),
  KEY `idx_rootsource` (`user_id`,`root`(30),`is_deleted`,`created_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='用户请求元数据表'

-- ----------------------------
-- Table structure for uploads
-- ----------------------------
DROP TABLE IF EXISTS `uploads`;
CREATE TABLE `uploads` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '上传记录ID，从10000开始',
  `upload_path` VARCHAR(255) NOT NULL COMMENT '上传后的文件路径',
  `user_id` BIGINT NOT NULL COMMENT '上传者用户ID',
  `is_public` TINYINT NOT NULL DEFAULT 0 COMMENT '是否公开，0-否，1-是',
  `origin_name` VARCHAR(255) NOT NULL COMMENT '原始文件名',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传创建时间',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '上传状态：0-uploading, 1-completed, 2-failed',
  PRIMARY KEY (`id`),
  KEY `idx_upload_path` (`upload_path`(30)),
  KEY `idx_user_id` (`user_id`, `status`, `created_at`),
  KEY `idx_status` (`status`, `created_at`)
) ENGINE=InnoDB AUTO_INCREMENT=10000 DEFAULT CHARSET=utf8mb4 COMMENT='前端文件上传跟踪表';
