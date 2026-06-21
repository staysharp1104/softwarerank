-- 多平台软件库榜单爬取系统 - 数据库表结构
-- 数据库: software_analyzer
-- 字符集: utf8mb4

DROP TABLE IF EXISTS `app_details`;
DROP TABLE IF EXISTS `app_logs`;
DROP TABLE IF EXISTS `apps`;
DROP TABLE IF EXISTS `rank_apps`;
DROP TABLE IF EXISTS `crawl_tasks`;
DROP TABLE IF EXISTS `scheduler_config`;

-- 1. 软件榜单表 (增量快照)
CREATE TABLE `rank_apps` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_id` varchar(64) NOT NULL COMMENT '软件唯一ID',
  `rank` varchar(16) DEFAULT '' COMMENT '榜单排名',
  `title` varchar(512) NOT NULL COMMENT '软件名称',
  `developer` varchar(256) DEFAULT '' COMMENT '开发者',
  `app_url` varchar(1024) DEFAULT '' COMMENT '软件详情页链接',
  `description` text COMMENT '软件简介',
  `status` varchar(32) DEFAULT '' COMMENT '软件状态',
  `download_count` varchar(64) DEFAULT '' COMMENT '下载量',
  `rating` varchar(16) DEFAULT '' COMMENT '评分',
  `category_label` varchar(128) DEFAULT '' COMMENT '分类标签',
  `source` varchar(32) DEFAULT '' COMMENT '来源平台: harmonyos/appstore/tencent/...',
  `cover_url` varchar(512) DEFAULT '' COMMENT '封面图标URL',
  `rank_type` varchar(32) DEFAULT '' COMMENT '榜单类型',
  -- 鸿蒙专属
  `harmony_tag` varchar(64) DEFAULT '' COMMENT '鸿蒙榜单权重标签',
  `is_official_selected` tinyint DEFAULT 0 COMMENT '鸿蒙官方精选',
  `is_new_ranked` tinyint DEFAULT 0 COMMENT '鸿蒙上新标识',
  `adapt_type` varchar(16) DEFAULT '' COMMENT '鸿蒙适配类型: native/adapted',
  `platform_label` varchar(32) DEFAULT '' COMMENT '鸿蒙平台标签: harmonyos/android',
  -- 苹果专属
  `app_rank_dimension` varchar(16) DEFAULT '' COMMENT '苹果榜单维度: free/paid/grossing',
  `is_editor_choice` tinyint DEFAULT 0 COMMENT '苹果编辑精选',
  `is_featured` tinyint DEFAULT 0 COMMENT '苹果主推标签',
  `rank_heat_index` varchar(32) DEFAULT '' COMMENT '苹果热度指数',
  -- 腾讯专属
  `tencent_rating` varchar(8) DEFAULT '' COMMENT '腾讯应用评级: S/A/B/C',
  `surge_heat_value` varchar(32) DEFAULT '' COMMENT '腾讯飙升热度值',
  `is_star_app` tinyint DEFAULT 0 COMMENT '腾讯星APP精选标识',
  `social_share_heat` varchar(32) DEFAULT '' COMMENT '腾讯社交分享热度',
  `rank_growth_weight` varchar(32) DEFAULT '' COMMENT '腾讯榜单增速权重',
  `track_type` varchar(16) DEFAULT '' COMMENT '腾讯赛道: software/game',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_source_app_rank` (`source`,`app_id`,`rank_type`),
  KEY `idx_source` (`source`),
  KEY `idx_rank_type` (`rank_type`),
  KEY `idx_core` (`source`,`rank_type`),
  KEY `idx_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 2. 软件主表
CREATE TABLE `apps` (
  `app_id` varchar(64) NOT NULL,
  `title` varchar(512) NOT NULL,
  `developer` varchar(256) DEFAULT '',
  `app_url` varchar(1024) DEFAULT '',
  `intro` text,
  `category` varchar(128) DEFAULT '' COMMENT '主分类',
  `size` varchar(64) DEFAULT '' COMMENT '软件大小',
  `version` varchar(64) DEFAULT '' COMMENT '最新版本',
  `update_time` varchar(64) DEFAULT '' COMMENT '更新时间',
  `rating` varchar(16) DEFAULT '' COMMENT '评分',
  `rating_count` varchar(32) DEFAULT '' COMMENT '评分人数',
  `download_count` varchar(64) DEFAULT '' COMMENT '下载量',
  `source` varchar(32) DEFAULT '' COMMENT '来源平台',
  `crawl_status` tinyint DEFAULT 0 COMMENT '0=未爬,1=爬取中,2=已完成,3=失败',
  -- 鸿蒙专属
  `adapt_type` varchar(16) DEFAULT '' COMMENT 'native/adapted',
  `scene_adapt_tags` varchar(256) DEFAULT '' COMMENT '全场景适配标识',
  `official_rank_level` varchar(16) DEFAULT '' COMMENT '官方推荐等级',
  `is_harmony_app` tinyint DEFAULT 0,
  -- 苹果专属
  `primary_category` varchar(128) DEFAULT '' COMMENT '苹果主分类',
  `secondary_category` varchar(128) DEFAULT '' COMMENT '苹果副分类',
  `has_in_app_purchase` tinyint DEFAULT 0,
  `purchase_tier` varchar(32) DEFAULT '' COMMENT '内购档次',
  `compatible_ios_version` varchar(64) DEFAULT '' COMMENT '兼容iOS版本',
  `region_availability` varchar(256) DEFAULT '' COMMENT '上架地区',
  `version_history` text COMMENT '版本迭代记录JSON',
  `is_appstore_app` tinyint DEFAULT 0,
  -- 腾讯专属
  `track_type` varchar(16) DEFAULT '' COMMENT '腾讯赛道: software/game',
  `weekly_rating` varchar(8) DEFAULT '' COMMENT '腾讯周度定级: S/A/B/C',
  `download_growth_rate` varchar(32) DEFAULT '' COMMENT '腾讯下载增速',
  `activity_index` varchar(32) DEFAULT '' COMMENT '腾讯活跃指数',
  `official_cert_tags` varchar(256) DEFAULT '' COMMENT '腾讯官方认证标签',
  `is_tencent_app` tinyint DEFAULT 0,
  -- 通用
  `cover_url` varchar(512) DEFAULT '',
  `cover_path` varchar(256) DEFAULT '',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`app_id`),
  KEY `idx_source` (`source`),
  KEY `idx_core` (`is_harmony_app`,`is_appstore_app`,`is_tencent_app`),
  KEY `idx_status` (`crawl_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 3. 软件详情资源表
CREATE TABLE `app_details` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app_id` varchar(64) NOT NULL,
  `detail_type` varchar(32) NOT NULL COMMENT 'intro/changelog/params/screenshot/privacy/permissions/rating_desc/hot_comments',
  `file_path` varchar(256) DEFAULT '',
  `file_size` int DEFAULT 0,
  `source` varchar(32) DEFAULT '',
  `url` varchar(1024) DEFAULT '',
  `extra_info` text COMMENT 'JSON格式,存三平台生态专属参数',
  `crawl_status` tinyint DEFAULT 0 COMMENT '0=未爬,1=已完成,2=跳过',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_app_detail` (`app_id`,`detail_type`),
  KEY `idx_app_id` (`app_id`),
  KEY `idx_source` (`source`),
  KEY `idx_status` (`crawl_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 4. 任务调度表 (复用小说系统结构)
CREATE TABLE `crawl_tasks` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `task_type` varchar(32) NOT NULL COMMENT 'crawl_rank/crawl_app_info/crawl_app_detail/download_icon/software_rank_weekly_refresh',
  `source` varchar(32) DEFAULT '',
  `target_id` varchar(64) DEFAULT '',
  `status` tinyint DEFAULT 0 COMMENT '0=待执行,1=执行中,2=成功,3=失败',
  `retry_count` int DEFAULT 0,
  `error_msg` text,
  `priority` int DEFAULT 0,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_status` (`status`,`priority`),
  KEY `idx_type` (`task_type`,`source`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 5. 操作日志表
CREATE TABLE `app_logs` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app_id` varchar(64) DEFAULT NULL,
  `role` varchar(16) DEFAULT 'system',
  `content` text,
  `source` varchar(32) DEFAULT '',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_app` (`app_id`),
  KEY `idx_source` (`source`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 6. 定时任务配置表
CREATE TABLE `scheduler_config` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `cron_expr` VARCHAR(64) NOT NULL DEFAULT '0 2 * * 0' COMMENT '全局 cron 表达式',
  `enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `weekday` INT NOT NULL DEFAULT 0,
  `hour` INT NOT NULL DEFAULT 2,
  `minute` INT NOT NULL DEFAULT 0,
  `harmony_hour` int DEFAULT 2 COMMENT '鸿蒙刷新小时',
  `harmony_minute` int DEFAULT 0 COMMENT '鸿蒙刷新分钟',
  `harmony_retry` int DEFAULT 3 COMMENT '鸿蒙重试次数',
  `appstore_hour` int DEFAULT 3 COMMENT '苹果刷新小时',
  `appstore_minute` int DEFAULT 0 COMMENT '苹果刷新分钟',
  `appstore_retry` int DEFAULT 3 COMMENT '苹果重试次数',
  `tencent_hour` int DEFAULT 4 COMMENT '腾讯刷新小时',
  `tencent_minute` int DEFAULT 0 COMMENT '腾讯刷新分钟',
  `tencent_retry` int DEFAULT 3 COMMENT '腾讯重试次数',
  `other_retry` int DEFAULT 3,
  `last_run_at` DATETIME DEFAULT NULL,
  `next_run_at` DATETIME DEFAULT NULL,
  `last_run_status` VARCHAR(32) DEFAULT '',
  `last_run_summary` VARCHAR(512) DEFAULT '',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='定时任务配置';
