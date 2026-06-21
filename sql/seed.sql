-- 初始配置数据

-- 定时任务默认配置 (每周日 02:00, 鸿蒙02:00, 苹果03:00, 腾讯04:00)
INSERT IGNORE INTO `scheduler_config` (
  `id`, `cron_expr`, `enabled`, `weekday`, `hour`, `minute`,
  `harmony_hour`, `harmony_minute`, `harmony_retry`,
  `appstore_hour`, `appstore_minute`, `appstore_retry`,
  `tencent_hour`, `tencent_minute`, `tencent_retry`, `other_retry`
) VALUES (
  1, '0 2 * * 0', 1, 0, 2, 0,
  2, 0, 3,
  3, 0, 3,
  4, 0, 3, 3
);
