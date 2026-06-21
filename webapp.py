"""
软件榜单爬虫数据可视化看板 — Flask 后端 API 服务
三核心平台: harmonyos / appstore / tencent

启动: python webapp.py
访问: http://127.0.0.1:5000/
"""
import argparse
import json
import os
import threading
from flask import Flask, jsonify, request, render_template
from database import get_connection

# APScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = BackgroundScheduler()
scheduler_started = False


def _run_weekly_refresh_background(mode="all"):
    """后台线程执行每周刷新"""
    from main import step_weekly_refresh
    import config
    try:
        if mode == "all":
            sources = list(config.PLATFORM_LABELS.keys())
        else:
            sources = [mode] if mode in config.PLATFORM_LABELS else list(config.PLATFORM_LABELS.keys())
        step_weekly_refresh(sources)
    except Exception as e:
        print(f"[Scheduler] 刷新异常: {e}")


def init_scheduler():
    """根据数据库配置初始化 APScheduler"""
    global scheduler_started
    if scheduler_started:
        return
    try:
        from db_ops import get_scheduler_config
        cfg = get_scheduler_config()
        if not cfg or not cfg.get("enabled"):
            print("[Scheduler] 定时任务未启用")
            return
        cron = cfg.get("cron_expr", "0 2 * * 0")
        trigger = CronTrigger.from_crontab(cron)
        scheduler.add_job(
            lambda: _run_weekly_refresh_background("all"),
            trigger=trigger,
            id="weekly_refresh",
            replace_existing=True,
        )
        scheduler.start()
        scheduler_started = True
        print(f"[Scheduler] 定时任务已启动: cron={cron}")
    except Exception as e:
        print(f"[Scheduler] 初始化失败: {e}")


app = Flask(__name__)
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


# ================================================================
# DB 查询辅助
# ================================================================

def query(sql: str, params=None, dictionary=True):
    conn = get_connection()
    if not conn:
        return []
    try:
        cur = conn.cursor(dictionary=dictionary)
        cur.execute(sql, params or [])
        rows = cur.fetchall()
        return rows
    finally:
        cur.close()
        conn.close()


def _safe_int(val, default=1, min_val=1, max_val=10000):
    """安全转换整数参数"""
    try:
        v = int(val)
        if v < min_val:
            v = min_val
        if v > max_val:
            v = max_val
        return v
    except (ValueError, TypeError):
        return default


def query_one(sql: str, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params=None):
    conn = get_connection()
    if not conn:
        return 0
    try:
        cur = conn.cursor()
        cur.execute(sql, params or [])
        conn.commit()
        return cur.rowcount
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()


# ================================================================
# API: 统计概览 (三平台)
# ================================================================

@app.route("/api/stats")
def api_stats():
    data = {}

    # 总爬取软件数
    row = query_one("SELECT COUNT(*) AS cnt FROM apps")
    data["total_apps"] = row["cnt"] if row else 0

    # 各平台软件数
    rows = query("SELECT source, COUNT(*) AS cnt FROM apps GROUP BY source")
    data["apps_by_source"] = {r["source"]: r["cnt"] for r in rows}

    # 各平台榜单数
    rows = query("SELECT source, COUNT(*) AS cnt FROM rank_apps GROUP BY source")
    data["rankings_by_source"] = {r["source"]: r["cnt"] for r in rows}

    # 完成爬取数
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE crawl_status=2")
    data["completed_apps"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE crawl_status=3")
    data["failed_apps"] = row["cnt"] if row else 0

    # 榜单总量
    row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps")
    data["total_rankings"] = row["cnt"] if row else 0

    # 详情资源总量
    row = query_one("SELECT COUNT(*) AS cnt FROM app_details")
    data["total_details"] = row["cnt"] if row else 0

    # ---- 鸿蒙专项 ----
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_harmony_app=1")
    data["harmony_total_apps"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_harmony_app=1 AND adapt_type='native'")
    data["harmony_native_count"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_harmony_app=1 AND adapt_type='adapted'")
    data["harmony_adapted_count"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_harmony_app=1 AND crawl_status=2")
    data["harmony_detail_complete_rate"] = round(
        row["cnt"] / data["harmony_total_apps"] * 100, 1
    ) if data["harmony_total_apps"] > 0 else 0.0
    row = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='harmonyos' AND status=2")
    total_t = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='harmonyos'")
    data["harmony_task_success_rate"] = round(
        row["cnt"] / total_t["cnt"] * 100, 1
    ) if total_t and total_t["cnt"] > 0 else 0.0

    # ---- 苹果专项 ----
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_appstore_app=1")
    data["appstore_total_apps"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_appstore_app=1 AND crawl_status=2")
    data["appstore_detail_complete_rate"] = round(
        row["cnt"] / data["appstore_total_apps"] * 100, 1
    ) if data["appstore_total_apps"] > 0 else 0.0
    row = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='appstore' AND status=2")
    total_t = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='appstore'")
    data["appstore_task_success_rate"] = round(
        row["cnt"] / total_t["cnt"] * 100, 1
    ) if total_t and total_t["cnt"] > 0 else 0.0

    # ---- 腾讯专项 ----
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_tencent_app=1")
    data["tencent_total_apps"] = row["cnt"] if row else 0
    row = query_one("SELECT COUNT(*) AS cnt FROM apps WHERE is_tencent_app=1 AND crawl_status=2")
    data["tencent_detail_complete_rate"] = round(
        row["cnt"] / data["tencent_total_apps"] * 100, 1
    ) if data["tencent_total_apps"] > 0 else 0.0
    row = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='tencent' AND status=2")
    total_t = query_one("SELECT COUNT(*) AS cnt FROM crawl_tasks WHERE source='tencent'")
    data["tencent_task_success_rate"] = round(
        row["cnt"] / total_t["cnt"] * 100, 1
    ) if total_t and total_t["cnt"] > 0 else 0.0

    # ---- 赛事专项统计 ----
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps r
                     WHERE r.source='harmonyos'
                     AND (r.title LIKE '%创新赛%' OR r.title LIKE '%HDC%' OR r.title LIKE '%精品%')""")
    data["harmony_event_apps"] = row["cnt"] if row else 0

    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps r
                     WHERE r.source='harmonyos'
                     AND (r.title LIKE '%卡片%' OR r.title LIKE '%木鱼%' OR r.title LIKE '%桌面%')""")
    data["harmony_card_apps"] = row["cnt"] if row else 0

    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps r
                     WHERE r.source='harmonyos'
                     AND (r.title LIKE '%解压%' OR r.title LIKE '%治愈%' OR r.title LIKE '%冥想%')""")
    data["harmony_comfort_apps"] = row["cnt"] if row else 0

    # ---- HDC2026 小而美统计 ----
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%小而美%' OR title LIKE '%HDC%' OR title LIKE '%星光大道%')""")
    data["hdc_apps_total"] = row["cnt"] if row else 0

    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%木鱼%' OR title LIKE '%治愈%' OR title LIKE '%解压%')""")
    data["hdc_comfort_count"] = row["cnt"] if row else 0

    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND download_count LIKE '%千万%'""")
    data["s_level_count"] = row["cnt"] if row else 0

    # ---- 首页精选统计 ----
    row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE rank_type='featured'")
    data["home_feature_total"] = row["cnt"] if row else 0

    # ---- 定时任务状态 ----
    from db_ops import get_scheduler_config
    sc = get_scheduler_config()
    data["scheduler_enabled"] = bool(sc.get("enabled", False)) if sc else False
    data["scheduler_next_run"] = str(sc.get("next_run_at", "") or "") if sc else ""
    data["scheduler_last_run"] = str(sc.get("last_run_at", "") or "") if sc else ""
    data["scheduler_last_status"] = sc.get("last_run_status", "") if sc else ""

    return jsonify({"code": 0, "data": data})


# ================================================================
# API: 榜单数据
# ================================================================

@app.route("/api/rank-apps")
def api_rank_apps():
    source = request.args.get("source", "")
    rank_type = request.args.get("rank_type", "")
    keyword = request.args.get("keyword", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = []
    params = []
    if source:
        where.append("r.source=%s")
        params.append(source)
    if rank_type:
        where.append("r.rank_type=%s")
        params.append(rank_type)
    if keyword:
        where.append("(r.title LIKE %s OR r.developer LIKE %s)")
        kw = f"%{keyword}%"
        params.extend([kw, kw])

    w_sql = "WHERE " + " AND ".join(where) if where else ""

    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM rank_apps r {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT r.*, a.crawl_status AS app_crawl_status
              FROM rank_apps r
              LEFT JOIN apps a ON r.app_id = a.app_id
              {w_sql}
              ORDER BY FIELD(r.source, 'harmonyos','appstore','tencent'), r.created_at DESC, r.id
              LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


# ================================================================
# API: 软件数据
# ================================================================

@app.route("/api/apps")
def api_apps():
    source = request.args.get("source", "")
    keyword = request.args.get("keyword", "")
    crawl_status = request.args.get("crawl_status", "")
    harmony_only = request.args.get("harmony_only", "")
    appstore_only = request.args.get("appstore_only", "")
    tencent_only = request.args.get("tencent_only", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = []
    params = []
    if source:
        where.append("source=%s")
        params.append(source)
    if keyword:
        where.append("(title LIKE %s OR developer LIKE %s OR app_id LIKE %s)")
        kw = f"%{keyword}%"
        params.extend([kw, kw, kw])
    if crawl_status:
        try:
            cs = int(crawl_status)
            if 0 <= cs <= 3:
                where.append("crawl_status=%s")
                params.append(cs)
        except (ValueError, TypeError):
            pass
    if harmony_only:
        where.append("is_harmony_app=1")
    if appstore_only:
        where.append("is_appstore_app=1")
    if tencent_only:
        where.append("is_tencent_app=1")

    w_sql = "WHERE " + " AND ".join(where) if where else ""

    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM apps {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT * FROM apps {w_sql}
              ORDER BY is_harmony_app DESC, is_appstore_app DESC, is_tencent_app DESC, created_at DESC
              LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/apps/<app_id>")
def api_app_detail(app_id):
    row = query_one("SELECT * FROM apps WHERE app_id=%s", [app_id])
    if not row:
        return jsonify({"code": 1, "msg": "软件不存在"})
    d_row = query_one("SELECT COUNT(*) AS cnt, SUM(file_size) AS total_size FROM app_details WHERE app_id=%s", [app_id])
    row["detail_count"] = d_row["cnt"] if d_row else 0
    row["detail_size_total"] = d_row["total_size"] if d_row else 0
    return jsonify({"code": 0, "data": row})


# ================================================================
# API: 详情资源
# ================================================================

@app.route("/api/app-details")
def api_app_details():
    source = request.args.get("source", "")
    app_id = request.args.get("app_id", "")
    detail_type = request.args.get("detail_type", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 30), 30, 1, 200)
    offset = (page - 1) * size

    where = []
    params = []
    if source:
        where.append("d.source=%s")
        params.append(source)
    if app_id:
        where.append("d.app_id=%s")
        params.append(app_id)
    if detail_type:
        where.append("d.detail_type=%s")
        params.append(detail_type)

    w_sql = "WHERE " + " AND ".join(where) if where else ""

    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM app_details d {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT d.*, a.title AS app_title, a.developer AS app_developer
              FROM app_details d
              LEFT JOIN apps a ON d.app_id = a.app_id
              {w_sql}
              ORDER BY d.app_id, d.detail_type
              LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/app-details/<int:did>/content")
def api_detail_content(did):
    row = query_one("SELECT file_path, app_id FROM app_details WHERE id=%s", [did])
    if not row or not row["file_path"]:
        return jsonify({"code": 1, "msg": "详情或文件不存在"})
    filepath = os.path.join(DATA_DIR, row["file_path"])
    if not os.path.exists(filepath):
        return jsonify({"code": 1, "msg": "详情文件不存在"})
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        return jsonify({"code": 0, "data": {"content": content, "app_id": row["app_id"]}})
    except Exception as e:
        return jsonify({"code": 1, "msg": f"读取失败: {e}"})


# ================================================================
# API: 任务数据
# ================================================================

@app.route("/api/tasks")
def api_tasks():
    task_type = request.args.get("task_type", "")
    source = request.args.get("source", "")
    status = request.args.get("status", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = []
    params = []
    if task_type:
        where.append("task_type=%s")
        params.append(task_type)
    if source:
        where.append("source=%s")
        params.append(source)
    if status:
        where.append("status=%s")
        params.append(int(status))

    w_sql = "WHERE " + " AND ".join(where) if where else ""

    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM crawl_tasks {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT * FROM crawl_tasks {w_sql}
              ORDER BY priority DESC, created_at DESC
              LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/tasks/<int:task_id>/retry", methods=["POST"])
def api_retry_task(task_id):
    row = query_one("SELECT * FROM crawl_tasks WHERE id=%s", [task_id])
    if not row:
        return jsonify({"code": 1, "msg": "任务不存在"})
    new_retry = (row["retry_count"] or 0) + 1
    execute("UPDATE crawl_tasks SET status=0, retry_count=%s WHERE id=%s", [new_retry, task_id])
    return jsonify({"code": 0, "msg": "任务已重置"})


# ================================================================
# API: 定时任务配置
# ================================================================

@app.route("/api/scheduler/config", methods=["GET"])
def api_get_scheduler_config():
    from db_ops import get_scheduler_config
    cfg = get_scheduler_config()
    return jsonify({"code": 0, "data": cfg})


@app.route("/api/scheduler/config", methods=["POST"])
def api_update_scheduler_config():
    from db_ops import update_scheduler_config
    data = request.get_json()
    if not data:
        return jsonify({"code": 1, "msg": "参数为空"})
    ok = update_scheduler_config(data)
    if ok:
        global scheduler_started
        if scheduler_started:
            scheduler.remove_all_jobs()
        scheduler_started = False
        init_scheduler()
        return jsonify({"code": 0, "msg": "配置已更新"})
    return jsonify({"code": 1, "msg": "更新失败"})


@app.route("/api/scheduler/trigger", methods=["POST"])
def api_trigger_weekly_refresh():
    """手动触发: mode=all/harmonyos/appstore/tencent"""
    data = request.get_json() or {}
    mode = data.get("mode", "all")
    t = threading.Thread(target=_run_weekly_refresh_background, args=(mode,), daemon=True)
    t.start()
    return jsonify({"code": 0, "msg": f"刷新任务已启动 ({mode})"})


@app.route("/api/scheduler/history")
def api_scheduler_history():
    from services.task_manager import get_weekly_refresh_tasks
    rows = get_weekly_refresh_tasks(10)
    return jsonify({"code": 0, "data": rows})


# ================================================================
# API: 鸿蒙赛事专项
# ================================================================

@app.route("/api/harmony/events")
def api_harmony_events():
    """鸿蒙赛事应用列表"""
    event = request.args.get("event", "")
    award = request.args.get("award", "")
    form = request.args.get("form", "")
    impact = request.args.get("impact", "")
    track = request.args.get("track", "")
    comfort_only = request.args.get("comfort_only", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = ["r.source='harmonyos'"]
    params = []

    if event:
        where.append("(r.title LIKE %s OR r.description LIKE %s)")
        kw = f"%{event}%"
        params.extend([kw, kw])
    if award:
        where.append("(r.title LIKE %s OR r.description LIKE %s)")
        kw = f"%{award}%"
        params.extend([kw, kw])
    if form == "widget":
        where.append("(r.title LIKE '%卡片%' OR r.title LIKE '%桌面%' OR r.title LIKE '%元服务%')")
    elif form == "lightweight":
        where.append("(r.title LIKE '%轻量%' OR r.title LIKE '%快应用%')")
    if impact:
        # 影响力通过下载量推算 (粗略过滤)
        impact_map = {"S": "download_count>=10000000 OR r.title LIKE '%千万%'",
                      "A": "download_count>=5000000",
                      "B": "download_count>=3000000",
                      "C": "download_count>=1000000"}
        cond = impact_map.get(impact, "")
        if cond:
            where.append(f"({cond})")
    if track:
        where.append("(r.title LIKE %s OR r.description LIKE %s)")
        kw = f"%{track}%"
        params.extend([kw, kw])
    if comfort_only:
        where.append("(r.title LIKE '%木鱼%' OR r.title LIKE '%解压%' OR r.title LIKE '%治愈%' OR r.title LIKE '%佛系%' OR r.title LIKE '%冥想%')")

    w_sql = "WHERE " + " AND ".join(where)
    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM rank_apps r {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT r.*, a.crawl_status AS app_crawl_status
              FROM rank_apps r
              LEFT JOIN apps a ON r.app_id = a.app_id
              {w_sql}
              ORDER BY r.created_at DESC, r.id
              LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/harmony/comfort-cards")
def api_harmony_comfort_cards():
    """敲木鱼同类卡片应用专区"""
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = """WHERE r.source='harmonyos' AND
               (r.title LIKE '%木鱼%' OR r.title LIKE '%解压%' OR r.title LIKE '%治愈%' 
                OR r.title LIKE '%佛系%' OR r.title LIKE '%冥想%' OR r.title LIKE '%卡片%')"""

    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM rank_apps r {where}")
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT r.*, a.crawl_status AS app_crawl_status
              FROM rank_apps r
              LEFT JOIN apps a ON r.app_id = a.app_id
              {where}
              ORDER BY r.download_count DESC, r.created_at DESC
              LIMIT %s OFFSET %s"""
    rows = query(sql, [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/harmony/event-stats")
def api_harmony_event_stats():
    """赛事专项统计"""
    stats = {}
    row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'")
    stats["total_harmony_apps"] = row["cnt"] if row else 0

    # 赛事应用
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%创新%' OR title LIKE '%HDC%' OR title LIKE '%赛事%')""")
    stats["event_apps"] = row["cnt"] if row else 0

    # 卡片应用
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%卡片%' OR title LIKE '%桌面%' OR title LIKE '%元服务%')""")
    stats["card_apps"] = row["cnt"] if row else 0

    # 治愈卡片
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%木鱼%' OR title LIKE '%解压%' OR title LIKE '%治愈%')""")
    stats["comfort_apps"] = row["cnt"] if row else 0

    # S级应用(通过下载量估算)
    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND download_count != ''
                     AND (download_count LIKE '%千万%' OR download_count LIKE '%亿%')""")
    stats["s_level_apps"] = row["cnt"] if row else 0

    return jsonify({"code": 0, "data": stats})


# ================================================================
# API: HDC2026 小而美专项
# ================================================================

@app.route("/api/harmony/hdc-apps")
def api_harmony_hdc_apps():
    """HDC小而美应用列表"""
    track = request.args.get("track", "")
    tech_tag = request.args.get("tech_tag", "")
    hdc_type = request.args.get("hdc_type", "")
    form = request.args.get("form", "")
    impact = request.args.get("impact", "")
    page = _safe_int(request.args.get("page", 1), 1, 1)
    size = _safe_int(request.args.get("size", 20), 20, 1, 200)
    offset = (page - 1) * size

    where = ["r.source='harmonyos'"]
    params = []

    if track:
        where.append("(r.title LIKE %s OR r.description LIKE %s)")
        kw = f"%{track}%"
        params.extend([kw, kw])
    if tech_tag:
        where.append("(r.title LIKE %s OR r.description LIKE %s)")
        kw = f"%{tech_tag}%"
        params.extend([kw, kw])
    if hdc_type == "star":
        where.append("(r.title LIKE '%星光大道%' OR r.title LIKE '%小而美%' OR r.title LIKE '%HDC2026%')")
    elif hdc_type == "finalist":
        where.append("(r.title LIKE '%入围%')")
    elif hdc_type == "official":
        where.append("(r.title LIKE '%官方精品%' OR r.title LIKE '%精品应用%')")
    if form == "widget":
        where.append("(r.title LIKE '%卡片%' OR r.title LIKE '%桌面%' OR r.title LIKE '%元服务%')")
    if impact:
        impact_map = {"S": "download_count>=10000000", "A": "download_count>=5000000",
                      "B": "download_count>=3000000", "C": "download_count>=1000000"}
        cond = impact_map.get(impact, "")
        if cond: where.append(f"({cond})")

    w_sql = "WHERE " + " AND ".join(where)
    count_row = query_one(f"SELECT COUNT(*) AS cnt FROM rank_apps r {w_sql}", params)
    total = count_row["cnt"] if count_row else 0

    sql = f"""SELECT r.*, a.crawl_status AS app_crawl_status
              FROM rank_apps r LEFT JOIN apps a ON r.app_id = a.app_id
              {w_sql}
              ORDER BY r.created_at DESC, r.id LIMIT %s OFFSET %s"""
    rows = query(sql, params + [size, offset])

    return jsonify({"code": 0, "data": {"list": rows, "total": total, "page": page, "size": size,
                                         "pages": (total + size - 1) // size if total > 0 else 0}})


@app.route("/api/harmony/hdc-stats")
def api_harmony_hdc_stats():
    """HDC小而美专项统计"""
    stats = {"total_harmony_apps": 0, "hdc_tracks": {}, "tech_tags": {}, "comfort_count": 0, "s_count": 0}

    row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'")
    stats["total_harmony_apps"] = row["cnt"] if row else 0

    for track in ["情绪治愈", "场景化效率", "技术创新", "校园&生活关怀"]:
        row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos' AND (title LIKE %s OR description LIKE %s)",
                       [f"%{track}%", f"%{track}%"])
        stats["hdc_tracks"][track] = row["cnt"] if row else 0

    for tag in ["AIGC", "3D", "多端协同", "场景感知"]:
        row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos' AND (title LIKE %s OR description LIKE %s)",
                       [f"%{tag}%", f"%{tag}%"])
        stats["tech_tags"][tag] = row["cnt"] if row else 0

    row = query_one("""SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos'
                     AND (title LIKE '%木鱼%' OR title LIKE '%解压%' OR title LIKE '%治愈%' OR title LIKE '%佛系%')""")
    stats["comfort_count"] = row["cnt"] if row else 0

    row = query_one("SELECT COUNT(*) AS cnt FROM rank_apps WHERE source='harmonyos' AND download_count LIKE '%千万%'")
    stats["s_count"] = row["cnt"] if row else 0

    return jsonify({"code": 0, "data": stats})


# ================================================================
# 前端页面
# ================================================================

@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/scheduler")
def scheduler_page():
    return render_template("scheduler.html")


# ================================================================
# 启动
# ================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="软件榜单数据看板")
    parser.add_argument("--port", "-p", type=int, default=5000, help="端口号")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="监听地址")
    args = parser.parse_args()
    init_scheduler()
    print(f"软件榜单数据看板启动: http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=True)
