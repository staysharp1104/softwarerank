"""任务管理器 - 爬取任务全生命周期管理"""
import config
from typing import Optional
from database import get_connection


def create_task(task_type: str, source: str, target_id: str = "",
                priority: int = 0) -> Optional[int]:
    """创建爬取任务"""
    sql = """INSERT INTO crawl_tasks (task_type, source, target_id, status, priority)
             VALUES (%s, %s, %s, %s, %s)"""
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (task_type, source, target_id, 0, priority))
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        conn.rollback()
        print(f"[TASK] 创建任务失败: {e}")
        return None
    finally:
        cursor.close()
        conn.close()


def create_rank_tasks(sources: list = None):
    """创建榜单爬取任务，按三核心平台优先级排序"""
    if sources is None:
        sources = list(config.PLATFORM_LABELS.keys())
    sources = _sort_by_priority(sources)
    count = 0
    for src in sources:
        priority = config.PLATFORM_PRIORITY_VALUES.get(src, 80)
        tid = create_task("crawl_rank", src, priority=priority)
        if tid:
            count += 1
    return count


def create_app_init_tasks(source: str, app_ids: list):
    """为指定平台的应用创建信息爬取任务"""
    count = 0
    priority = config.TASK_PRIORITY.get("crawl_app_info", 80)
    for app_id in app_ids:
        tid = create_task("crawl_app_info", source, app_id, priority=priority)
        if tid:
            count += 1
    return count


def create_app_detail_tasks(source: str, app_ids: list):
    """为指定平台的应用创建详情爬取任务"""
    count = 0
    priority = config.TASK_PRIORITY.get("crawl_app_detail", 60)
    for app_id in app_ids:
        tid = create_task("crawl_app_detail", source, app_id, priority=priority)
        if tid:
            count += 1
    return count


def create_weekly_refresh_task(source: str) -> Optional[int]:
    """创建每周刷新任务"""
    priority = config.PLATFORM_PRIORITY_VALUES.get(source, 80)
    return create_task("software_rank_weekly_refresh", source,
                       priority=priority)


def _sort_by_priority(sources: list) -> list:
    """按平台优先级排序: harmonyos > appstore > tencent > 第三方(字母序)"""
    core = [s for s in config.CORE_PLATFORMS if s in sources]
    other = sorted(s for s in sources if s not in config.CORE_PLATFORMS)
    return core + other


def get_pending_tasks(task_type: str = None, source: str = None) -> list:
    """获取待执行任务，按优先级降序排列"""
    sql = "SELECT * FROM crawl_tasks WHERE status=0"
    params = []
    if task_type:
        sql += " AND task_type=%s"
        params.append(task_type)
    if source:
        sql += " AND source=%s"
        params.append(source)
    sql += " ORDER BY priority DESC, created_at ASC"
    conn = get_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_weekly_refresh_tasks(limit: int = 10) -> list:
    """获取最近 N 次每周刷新任务记录"""
    conn = get_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM crawl_tasks WHERE task_type='software_rank_weekly_refresh' "
            "ORDER BY created_at DESC LIMIT %s",
            (limit,)
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def update_task_status(task_id: int, status: int, retry_count: int = None,
                       error_msg: str = ""):
    """更新任务状态"""
    sql = "UPDATE crawl_tasks SET status=%s"
    params = [status]
    if retry_count is not None:
        sql += ", retry_count=%s"
        params.append(retry_count)
    if error_msg:
        sql += ", error_msg=%s"
        params.append(error_msg)
    sql += " WHERE id=%s"
    params.append(task_id)
    conn = get_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"[TASK] 更新状态失败: {e}")
    finally:
        cursor.close()
        conn.close()


def mark_task_running(task_id: int):
    update_task_status(task_id, config.TASK_STATUS_RUNNING)


def mark_task_success(task_id: int):
    update_task_status(task_id, config.TASK_STATUS_SUCCESS)


def mark_task_failed(task_id: int, error_msg: str, retry_count: int = None):
    update_task_status(task_id, config.TASK_STATUS_FAILED,
                       retry_count=retry_count, error_msg=error_msg)


def mark_task_retry(task_id: int, current_retry: int, error_msg: str) -> bool:
    """重试任务 - 超过最大次数则标记失败"""
    new_retry = current_retry + 1
    if new_retry >= config.MAX_RETRIES:
        update_task_status(task_id, config.TASK_STATUS_FAILED,
                           retry_count=new_retry, error_msg=error_msg)
        return False
    update_task_status(task_id, config.TASK_STATUS_PENDING,
                       retry_count=new_retry, error_msg=error_msg)
    return True
