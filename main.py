"""
多平台软件库榜单爬取与可视化系统 — 主入口
三大核心平台: harmonyos / appstore / tencent

用法:
    python main.py                              全流程执行
    python main.py --source harmonyos           仅鸿蒙
    python main.py --source appstore            仅苹果
    python main.py --source tencent             仅腾讯
    python main.py --rank-only                  仅爬取榜单
    python main.py --weekly-refresh             每周刷新
    python main.py --home-feature               爬取首页精选
"""
import argparse
import time
import traceback
import config
from services.file_manager import ensure_dirs, save_detail_text, download_icon, download_screenshot
from services.task_manager import *
from db_ops import *
from crawlers.harmonyos import HarmonyOSCrawler
from crawlers.appstore import AppStoreCrawler
from crawlers.tencent import TencentCrawler
from crawlers.home_feature import crawl_all as crawl_home_features

# 爬虫映射 (按优先级排列)
CRAWLER_MAP = {
    "harmonyos": HarmonyOSCrawler,
    "appstore": AppStoreCrawler,
    "tencent": TencentCrawler,
}


def get_sorted_sources(sources: list) -> list:
    """按三核心平台优先级排序: harmonyos > appstore > tencent > 第三方"""
    core = [s for s in config.CORE_PLATFORMS if s in sources]
    other = sorted(s for s in sources if s not in config.CORE_PLATFORMS)
    return core + other


def get_crawler(source: str):
    cls = CRAWLER_MAP.get(source)
    if cls:
        return cls()
    raise ValueError(f"未知平台: {source}")


# ==================== Step 1: 爬取榜单 ====================

def step_crawl_rank(sources: list):
    """爬取所有平台的榜单数据"""
    print("\n" + "=" * 60)
    print("Step 1: 爬取榜单数据")
    print("=" * 60)
    sources = get_sorted_sources(sources)
    total_inserted = 0
    for src in sources:
        print(f"\n--- 平台: {config.PLATFORM_LABELS.get(src, src)} ---")
        try:
            crawler = get_crawler(src)
            records = crawler.crawl_rankings()
            if records:
                inserted = batch_insert_rank_apps(records)
                total_inserted += inserted
                print(f"  -> 榜单入库 {inserted}/{len(records)} 条")
                for r in records[:3]:
                    add_app_log(r["app_id"],
                                f"榜单爬取: {r['category_label']} 排名 {r['rank']}",
                                source=src)
            else:
                print(f"  -> 未获取到榜单数据")
            crawler.close_driver()
        except Exception as e:
            print(f"  -> 平台 {src} 爬取失败: {e}")
            traceback.print_exc()
    print(f"\nStep 1 完成, 共入库 {total_inserted} 条")


# ==================== Step 2: 榜单 -> 软件初始化 ====================

def step_init_apps(sources: list):
    """从榜单数据提取软件信息到 apps 表"""
    print("\n" + "=" * 60)
    print("Step 2: 初始化软件信息")
    print("=" * 60)
    sources = get_sorted_sources(sources)
    total = 0
    for src in sources:
        apps = get_distinct_apps_from_rank(src)
        # 过滤无效数据：跳过"未知应用"和空ID
        valid_apps = [a for a in apps if a.get("title","") != "未知应用" and a.get("app_id","")]
        skipped = len(apps) - len(valid_apps)
        for a in valid_apps:
            ok = init_app_from_rank(a)
            if ok:
                total += 1
        print(f"  [{src}] {len(valid_apps)} 个有效应用 (跳过 {skipped} 个无效)")
        task_count = create_app_init_tasks(src, [a["app_id"] for a in valid_apps])
        print(f"  [{src}] 创建 {task_count} 个信息爬取任务")
    print(f"\nStep 2 完成, 共初始化 {total} 个应用")


# ==================== Step 3: 爬取软件详情信息 ====================

def step_crawl_app_info(sources: list):
    """爬取榜单中每个软件的详细信息"""
    print("\n" + "=" * 60)
    print("Step 3: 爬取软件详细信息")
    print("=" * 60)
    tasks = get_pending_tasks("crawl_app_info")
    if not tasks:
        print("  无待处理的软件信息爬取任务")
        return

    for t in tasks:
        src = t["source"]
        app_id = t["target_id"]
        task_id = t["id"]
        if src not in sources:
            continue
        print(f"\n  爬取软件信息: [{src}] {app_id}")
        mark_task_running(task_id)

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT app_url FROM rank_apps WHERE app_id=%s AND source=%s LIMIT 1",
            (app_id, src))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row or not row.get("app_url"):
            mark_task_failed(task_id, "未找到 app_url")
            add_app_log(app_id, "软件信息爬取失败: 未找到 app_url", src)
            continue

        try:
            crawler = get_crawler(src)
            info = crawler.crawl_app_info(row["app_url"])
            if info.get("app_id"):
                info["crawl_status"] = config.CRAWL_STATUS_PENDING
                info.setdefault("cover_path", "")
                info.setdefault("intro", "")
                info.setdefault("category", "")
                insert_app(info)
                mark_task_success(task_id)
                add_app_log(app_id, "软件信息爬取成功", src)
                # 创建详情爬取任务
                create_task("crawl_app_detail", src, app_id,
                            priority=config.TASK_PRIORITY["crawl_app_detail"])
            else:
                mark_task_failed(task_id, "软件信息解析为空")
            crawler.close_driver()
        except Exception as e:
            mark_task_failed(task_id, str(e))
            add_app_log(app_id, f"软件信息爬取异常: {e}", src)
            print(f"    错误: {e}")
        time.sleep(config.BETWEEN_APP_DELAY)
    print("\nStep 3 完成")


# ==================== Step 4: 爬取详情资源 ====================

def step_crawl_app_details(sources: list):
    """爬取软件详情资源并保存为本地文件"""
    print("\n" + "=" * 60)
    print("Step 4: 爬取详情资源")
    print("=" * 60)
    ensure_dirs()

    tasks = get_pending_tasks("crawl_app_detail")
    if not tasks:
        print("  无待处理的详情爬取任务")
        return

    for t in tasks:
        src = t["source"]
        app_id = t["target_id"]
        task_id = t["id"]
        if src not in sources:
            continue
        print(f"\n  爬取详情资源: [{src}] {app_id}")
        mark_task_running(task_id)

        # 检查是否已爬取完成
        intro_done = get_app_detail_exists(app_id, "intro")
        changelog_done = get_app_detail_exists(app_id, "changelog")
        if intro_done and changelog_done:
            mark_task_success(task_id)
            print(f"    详情已存在，跳过")
            continue

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT app_url FROM rank_apps WHERE app_id=%s AND source=%s LIMIT 1",
            (app_id, src))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row or not row.get("app_url"):
            mark_task_failed(task_id, "未找到 app_url")
            continue

        try:
            crawler = get_crawler(src)
            detail = crawler.crawl_app_detail(row["app_url"])
            if not detail:
                mark_task_failed(task_id, "详情数据为空")
                continue

            # 保存各类型详情到本地文件
            detail_types = [
                ("intro", detail.get("intro_text", "")),
                ("changelog", detail.get("changelog_text", "")),
                ("params", detail.get("params_text", "")),
            ]

            for det_type, text in detail_types:
                if text and not get_app_detail_exists(app_id, det_type):
                    file_info = save_detail_text(app_id, det_type, text)
                    import json
                    insert_app_detail({
                        "app_id": app_id,
                        "detail_type": det_type,
                        "file_path": file_info["file_path"],
                        "file_size": file_info["file_size"],
                        "source": src,
                        "url": row["app_url"],
                        "extra_info": json.dumps(detail.get("extra_info", {}), ensure_ascii=False),
                        "crawl_status": 1,
                    })
                    print(f"    已保存: {det_type}")

            # 处理截图
            screenshots = detail.get("screenshots", [])
            for idx, ss_url in enumerate(screenshots):
                if not get_app_detail_exists(app_id, f"screenshot_{idx}"):
                    file_info = download_screenshot(ss_url, app_id, idx)
                    if file_info:
                        insert_app_detail({
                            "app_id": app_id,
                            "detail_type": f"screenshot_{idx}",
                            "file_path": file_info["file_path"] if isinstance(file_info, dict) else file_info,
                            "file_size": 0,
                            "source": src,
                            "url": ss_url,
                            "extra_info": "",
                            "crawl_status": 1,
                        })

            # 更新软件爬取状态
            update_app_crawl_status(app_id, config.CRAWL_STATUS_DONE)
            mark_task_success(task_id)
            add_app_log(app_id, "详情资源爬取完成", src)
            crawler.close_driver()

        except Exception as e:
            mark_task_failed(task_id, str(e))
            print(f"    错误: {e}")
        time.sleep(config.BETWEEN_APP_DELAY)
    print("\nStep 4 完成")


# ==================== Step 5: 下载图标 ====================

def step_download_icons(sources: list):
    """下载软件图标到本地"""
    print("\n" + "=" * 60)
    print("Step 5: 下载软件图标")
    print("=" * 60)
    ensure_dirs()

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT app_id, cover_url, source FROM apps "
        "WHERE cover_url!='' AND (cover_path='' OR cover_path IS NULL)")
    apps = cursor.fetchall()
    cursor.close()
    conn.close()

    for a in apps:
        if a["source"] not in sources:
            continue
        path = download_icon(a["cover_url"], a["app_id"], a["source"])
        if path:
            update_app_icon_path(a["app_id"], path)
            print(f"  -> 图标已保存: {a['app_id']}")
        time.sleep(0.5)
    print("\nStep 5 完成")


# ==================== 每周刷新 ====================

def step_weekly_refresh(sources: list):
    """每周刷新: 榜单 -> 数据比对 -> 增量爬取"""
    print("\n" + "=" * 60)
    print("每周榜单刷新 (software_rank_weekly_refresh)")
    print("=" * 60)

    sources = get_sorted_sources(sources)
    total_new = 0
    total_updated = 0

    for src in sources:
        print(f"\n--- 平台: {config.PLATFORM_LABELS.get(src, src)} ---")
        task_id = create_weekly_refresh_task(src)
        if task_id:
            mark_task_running(task_id)

        try:
            # 1. 爬取榜单
            crawler = get_crawler(src)
            records = crawler.crawl_rankings()
            if records:
                inserted = batch_insert_rank_apps(records)
                print(f"  -> 榜单入库 {inserted}/{len(records)} 条")

            # 2. 数据比对
            apps_from_rank = get_distinct_apps_from_rank(src)
            # 过滤无效数据
            valid_apps = [a for a in apps_from_rank if a.get("title","") != "未知应用" and a.get("app_id","")]
            new_apps = 0
            updated_apps = 0

            for a in valid_apps:
                app_id = a["app_id"]
                if get_app_exists(app_id):
                    # 存量: 更新信息，不改 crawl_status
                    update_app_from_rank(a)
                    updated_apps += 1
                else:
                    # 新应用: 完整初始化
                    init_app_from_rank(a)
                    create_task("crawl_app_info", src, app_id,
                                priority=config.TASK_PRIORITY["crawl_app_info"])
                    new_apps += 1

            print(f"  -> 存量更新 {updated_apps} 个，新应用发现 {new_apps} 个 (过滤 {len(apps_from_rank)-len(valid_apps)} 个无效)")

            # 3. 爬取新应用的详细信息
            step_crawl_app_info([src])

            # 4. 爬取新应用的详情资源
            step_crawl_app_details([src])

            # 5. 下载图标
            step_download_icons([src])

            if task_id:
                mark_task_success(task_id)

            total_new += new_apps
            total_updated += updated_apps
            crawler.close_driver()

        except Exception as e:
            print(f"  -> {src} 刷新失败: {e}")
            traceback.print_exc()
            if task_id:
                mark_task_failed(task_id, str(e))

    summary = f"新应用{total_new}个,更新{total_updated}个"
    status = "success" if total_new + total_updated > 0 else "failed"
    update_scheduler_run_result(status, summary)
    print(f"\n每周刷新完成: {summary}")


# ==================== 全流程 ====================

def run_full_pipeline(sources: list):
    """全流程执行"""
    start = time.time()
    print("=" * 60)
    print("多平台软件库榜单爬取系统")
    print(f"  目标平台: {', '.join(config.PLATFORM_LABELS.get(s,s) for s in sources)}")
    print("=" * 60)

    task_count = create_rank_tasks(sources)
    print(f"\n已创建 {task_count} 个榜单爬取任务")

    step_crawl_rank(sources)
    step_init_apps(sources)
    step_crawl_app_info(sources)
    step_crawl_app_details(sources)
    step_download_icons(sources)

    elapsed = time.time() - start
    print(f"\n全流程执行完毕! 耗时: {elapsed:.1f}s")


def step_home_feature():
    """爬取三大商店首页分类精选"""
    print("\n" + "=" * 60)
    print("三大应用商店首页分类爬取")
    print("=" * 60)
    from crawlers.home_feature import crawl_all
    results = crawl_all()
    if results:
        inserted = batch_insert_rank_apps(results)
        print(f"\n入库 {inserted}/{len(results)} 条")
    print("\n首页分类爬取完成")


def main():
    parser = argparse.ArgumentParser(description="多平台软件库榜单爬取系统")
    parser.add_argument("--source", "-s", nargs="+",
                        choices=list(config.PLATFORM_LABELS.keys()) + ["all"],
                        default=["all"],
                        help="目标平台 (默认 all)")
    parser.add_argument("--rank-only", action="store_true", help="仅执行榜单爬取")
    parser.add_argument("--app-info-only", action="store_true", help="仅执行软件信息爬取")
    parser.add_argument("--detail-only", action="store_true", help="仅执行详情资源爬取")
    parser.add_argument("--icon-only", action="store_true", help="仅执行图标下载")
    parser.add_argument("--init-only", action="store_true", help="仅执行榜单->软件初始化")
    parser.add_argument("--weekly-refresh", action="store_true", help="每周榜单刷新")
    parser.add_argument("--home-feature", action="store_true", help="爬取首页分类精选")

    args = parser.parse_args()
    all_sources = list(config.PLATFORM_LABELS.keys())
    sources = all_sources if "all" in args.source else args.source

    if args.rank_only:
        step_crawl_rank(sources)
    elif args.app_info_only:
        step_crawl_app_info(sources)
    elif args.detail_only:
        step_crawl_app_details(sources)
    elif args.icon_only:
        step_download_icons(sources)
    elif args.init_only:
        step_init_apps(sources)
    elif args.weekly_refresh:
        step_weekly_refresh(sources)
    elif args.home_feature:
        step_home_feature()
    else:
        run_full_pipeline(sources)


if __name__ == "__main__":
    main()
