"""数据库 CRUD 操作层 - 完全对标小说系统 db_ops.py"""
from typing import Optional
from database import get_connection
import config


# ============================================================
# rank_apps 操作
# ============================================================

_RANK_FIELDS = [
    "app_id","rank","title","developer","app_url","description",
    "status","download_count","rating","category_label","source","cover_url",
    "rank_type","harmony_tag","is_official_selected","is_new_ranked",
    "adapt_type","platform_label","app_rank_dimension","is_editor_choice",
    "is_featured","rank_heat_index","tencent_rating","surge_heat_value",
    "is_star_app","social_share_heat","rank_growth_weight","track_type",
]


def _ensure_rank_fields(data: dict) -> dict:
    """确保所有字段都有默认值，防止参数化查询缺少key"""
    d = {}
    for f in _RANK_FIELDS:
        d[f] = data.get(f, "")
    # 处理数值字段
    for bool_f in ["is_official_selected","is_new_ranked","is_editor_choice","is_featured","is_star_app"]:
        if bool_f in data:
            d[bool_f] = int(data[bool_f])
    return d


def insert_rank_app(data: dict) -> bool:
    """插入单条榜单数据（source+app_id+rank_type 去重）"""
    data = _ensure_rank_fields(data)
    sql = """INSERT IGNORE INTO rank_apps
             (app_id, `rank`, title, developer, app_url, description,
              status, download_count, rating, category_label, source, cover_url,
              rank_type, harmony_tag, is_official_selected, is_new_ranked,
              adapt_type, platform_label, app_rank_dimension, is_editor_choice,
              is_featured, rank_heat_index, tencent_rating, surge_heat_value,
              is_star_app, social_share_heat, rank_growth_weight, track_type)
             VALUES (%(app_id)s, %(rank)s, %(title)s, %(developer)s, %(app_url)s,
                     %(description)s, %(status)s, %(download_count)s, %(rating)s,
                     %(category_label)s, %(source)s, %(cover_url)s,
                     %(rank_type)s, %(harmony_tag)s, %(is_official_selected)s,
                     %(is_new_ranked)s, %(adapt_type)s, %(platform_label)s,
                     %(app_rank_dimension)s, %(is_editor_choice)s,
                     %(is_featured)s, %(rank_heat_index)s, %(tencent_rating)s,
                     %(surge_heat_value)s, %(is_star_app)s, %(social_share_heat)s,
                     %(rank_growth_weight)s, %(track_type)s)"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(sql, data)
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        print(f"[DB] 插入榜单失败: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def batch_insert_rank_apps(records: list) -> int:
    """批量插入榜单数据"""
    if not records:
        return 0
    # 确保每条记录都有所有字段
    records = [_ensure_rank_fields(r) for r in records]
    sql = """INSERT IGNORE INTO rank_apps
             (app_id, `rank`, title, developer, app_url, description,
              status, download_count, rating, category_label, source, cover_url,
              rank_type, harmony_tag, is_official_selected, is_new_ranked,
              adapt_type, platform_label, app_rank_dimension, is_editor_choice,
              is_featured, rank_heat_index, tencent_rating, surge_heat_value,
              is_star_app, social_share_heat, rank_growth_weight, track_type)
             VALUES (%(app_id)s, %(rank)s, %(title)s, %(developer)s, %(app_url)s,
                     %(description)s, %(status)s, %(download_count)s, %(rating)s,
                     %(category_label)s, %(source)s, %(cover_url)s,
                     %(rank_type)s, %(harmony_tag)s, %(is_official_selected)s,
                     %(is_new_ranked)s, %(adapt_type)s, %(platform_label)s,
                     %(app_rank_dimension)s, %(is_editor_choice)s,
                     %(is_featured)s, %(rank_heat_index)s, %(tencent_rating)s,
                     %(surge_heat_value)s, %(is_star_app)s, %(social_share_heat)s,
                     %(rank_growth_weight)s, %(track_type)s)"""
    conn = get_connection()
    if not conn:
        return 0
    try:
        cursor = conn.cursor()
        cursor.executemany(sql, records)
        conn.commit()
        return cursor.rowcount
    except Exception as e:
        conn.rollback()
        print(f"[DB] 批量插入榜单失败: {e}")
        return 0
    finally:
        cursor.close()
        conn.close()


def get_distinct_apps_from_rank(source: str) -> list:
    """从榜单获取某平台去重 app 列表"""
    sql = """SELECT DISTINCT app_id, title, developer, source, app_url, cover_url, description
             FROM rank_apps WHERE source=%s"""
    conn = get_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, (source,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


# ============================================================
# apps 操作
# ============================================================

def insert_app(data: dict) -> bool:
    """插入软件主信息（REPLACE 实现去重更新）"""
    sql = """REPLACE INTO apps
             (app_id, title, developer, app_url, intro, category,
              size, version, update_time, rating, rating_count, download_count,
              source, crawl_status, adapt_type, scene_adapt_tags,
              official_rank_level, is_harmony_app, primary_category,
              secondary_category, has_in_app_purchase, purchase_tier,
              compatible_ios_version, region_availability, version_history,
              is_appstore_app, track_type, weekly_rating, download_growth_rate,
              activity_index, official_cert_tags, is_tencent_app,
              cover_url, cover_path)
             VALUES (%(app_id)s, %(title)s, %(developer)s, %(app_url)s, %(intro)s,
                     %(category)s, %(size)s, %(version)s, %(update_time)s,
                     %(rating)s, %(rating_count)s, %(download_count)s,
                     %(source)s, %(crawl_status)s, %(adapt_type)s,
                     %(scene_adapt_tags)s, %(official_rank_level)s,
                     %(is_harmony_app)s, %(primary_category)s,
                     %(secondary_category)s, %(has_in_app_purchase)s,
                     %(purchase_tier)s, %(compatible_ios_version)s,
                     %(region_availability)s, %(version_history)s,
                     %(is_appstore_app)s, %(track_type)s, %(weekly_rating)s,
                     %(download_growth_rate)s, %(activity_index)s,
                     %(official_cert_tags)s, %(is_tencent_app)s,
                     %(cover_url)s, %(cover_path)s)"""
    _safe_clamp(data)
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(sql, data)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[DB] 插入软件失败: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def _safe_clamp(data: dict):
    """安全钳位数值字段"""
    for key in ("rating_count", "download_count"):
        if key in data:
            try:
                v = int(data[key])
                if v < 0:
                    v = 0
                if v > 999999999:
                    v = 0
                data[key] = str(v)
            except (ValueError, TypeError):
                data[key] = "0"


def init_app_from_rank(rank_data: dict) -> bool:
    """从榜单数据初始化软件到 apps 表"""
    app = {
        "app_id": rank_data["app_id"],
        "title": rank_data.get("title", ""),
        "developer": rank_data.get("developer", ""),
        "app_url": rank_data.get("app_url", ""),
        "intro": rank_data.get("description", ""),
        "category": rank_data.get("category_label", ""),
        "size": "",
        "version": "",
        "update_time": "",
        "rating": rank_data.get("rating", ""),
        "rating_count": "",
        "download_count": rank_data.get("download_count", ""),
        "source": rank_data["source"],
        "crawl_status": 0,
        "adapt_type": rank_data.get("adapt_type", ""),
        "scene_adapt_tags": "",
        "official_rank_level": "",
        "is_harmony_app": 1 if rank_data.get("source") == "harmonyos" else 0,
        "primary_category": "",
        "secondary_category": "",
        "has_in_app_purchase": 0,
        "purchase_tier": "",
        "compatible_ios_version": "",
        "region_availability": "",
        "version_history": "",
        "is_appstore_app": 1 if rank_data.get("source") == "appstore" else 0,
        "track_type": rank_data.get("track_type", ""),
        "weekly_rating": rank_data.get("tencent_rating", ""),
        "download_growth_rate": "",
        "activity_index": "",
        "official_cert_tags": "",
        "is_tencent_app": 1 if rank_data.get("source") == "tencent" else 0,
        "cover_url": rank_data.get("cover_url", ""),
        "cover_path": "",
    }
    return insert_app(app)


def get_app_exists(app_id: str) -> bool:
    """检查软件是否已存在"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM apps WHERE app_id=%s LIMIT 1", (app_id,))
        return cursor.fetchone() is not None
    except Exception:
        return False
    finally:
        cursor.close()
        conn.close()


def update_app_from_rank(rank_data: dict) -> bool:
    """更新软件信息字段，不改动 crawl_status"""
    sql = """UPDATE apps SET
             title=%s, developer=%s, app_url=%s, intro=%s,
             category=%s, rating=%s, download_count=%s, cover_url=%s
             WHERE app_id=%s"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (
            rank_data.get("title", ""),
            rank_data.get("developer", ""),
            rank_data.get("app_url", ""),
            rank_data.get("description", ""),
            rank_data.get("category_label", ""),
            rank_data.get("rating", ""),
            rank_data.get("download_count", ""),
            rank_data.get("cover_url", ""),
            rank_data.get("app_id", ""),
        ))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


def get_pending_crawl_apps(source: Optional[str] = None) -> list:
    """获取待爬取详情的应用列表"""
    sql = "SELECT * FROM apps WHERE crawl_status=0"
    params = []
    if source:
        sql += " AND source=%s"
        params.append(source)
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


def update_app_crawl_status(app_id: str, status: int, extra: dict = None):
    """更新软件爬取状态"""
    sql = "UPDATE apps SET crawl_status=%s"
    params = [status]
    if extra:
        for k, v in extra.items():
            sql += f", {k}=%s"
            params.append(v)
    sql += " WHERE app_id=%s"
    params.append(app_id)
    conn = get_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
    except Exception as e:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


def update_app_icon_path(app_id: str, cover_path: str):
    """更新图标本地路径"""
    sql = "UPDATE apps SET cover_path=%s WHERE app_id=%s"
    conn = get_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (cover_path, app_id))
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


# ============================================================
# app_details 操作
# ============================================================

def insert_app_detail(data: dict) -> bool:
    """插入详情资源（app_id+detail_type 去重）"""
    sql = """INSERT IGNORE INTO app_details
             (app_id, detail_type, file_path, file_size, source, url, extra_info, crawl_status)
             VALUES (%(app_id)s, %(detail_type)s, %(file_path)s, %(file_size)s,
                     %(source)s, %(url)s, %(extra_info)s, %(crawl_status)s)"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(sql, data)
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        print(f"[DB] 插入详情失败: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def get_app_detail_exists(app_id: str, detail_type: str) -> bool:
    """检查某类型详情是否已爬取完成"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM app_details WHERE app_id=%s AND detail_type=%s AND crawl_status=1 LIMIT 1",
            (app_id, detail_type))
        return cursor.fetchone() is not None
    except Exception:
        return False
    finally:
        cursor.close()
        conn.close()


# ============================================================
# app_logs 操作
# ============================================================

def add_app_log(app_id: str, content: str, source: str = "", role: str = "system"):
    """添加软件操作日志"""
    sql = "INSERT INTO app_logs (app_id, role, content, source) VALUES (%s, %s, %s, %s)"
    conn = get_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (app_id, role, content, source))
        conn.commit()
    except Exception as e:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()


# ============================================================
# scheduler_config 操作
# ============================================================

def get_scheduler_config() -> dict:
    """获取定时任务配置"""
    conn = get_connection()
    if not conn:
        return {}
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM scheduler_config WHERE id=1")
        row = cursor.fetchone()
        return row or {}
    except Exception:
        return {}
    finally:
        cursor.close()
        conn.close()


def update_scheduler_config(data: dict) -> bool:
    """更新定时任务配置（含三平台独立配置）"""
    sql = """UPDATE scheduler_config SET
             cron_expr=%s, enabled=%s, weekday=%s, hour=%s, minute=%s,
             harmony_hour=%s, harmony_minute=%s, harmony_retry=%s,
             appstore_hour=%s, appstore_minute=%s, appstore_retry=%s,
             tencent_hour=%s, tencent_minute=%s, tencent_retry=%s,
             other_retry=%s
             WHERE id=1"""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (
            data.get("cron_expr", "0 2 * * 0"),
            int(data.get("enabled", 1)),
            int(data.get("weekday", 0)),
            int(data.get("hour", 2)),
            int(data.get("minute", 0)),
            int(data.get("harmony_hour", 2)),
            int(data.get("harmony_minute", 0)),
            int(data.get("harmony_retry", 3)),
            int(data.get("appstore_hour", 3)),
            int(data.get("appstore_minute", 0)),
            int(data.get("appstore_retry", 3)),
            int(data.get("tencent_hour", 4)),
            int(data.get("tencent_minute", 0)),
            int(data.get("tencent_retry", 3)),
            int(data.get("other_retry", 3)),
        ))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[DB] 更新定时配置失败: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def update_scheduler_run_result(status: str, summary: str = ""):
    """更新定时任务执行结果"""
    sql = """UPDATE scheduler_config SET
             last_run_at=NOW(), next_run_at=NOW(),
             last_run_status=%s, last_run_summary=%s
             WHERE id=1"""
    conn = get_connection()
    if not conn:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(sql, (status, summary))
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()
