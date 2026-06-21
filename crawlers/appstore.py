"""苹果App Store爬虫 (appstore) - iTunes API + 页面解析"""
import re
import time
import requests
import config
from crawlers.base import BaseAppCrawler


class AppStoreCrawler(BaseAppCrawler):
    """苹果App Store爬虫 - 核心平台2"""

    ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"
    ITUNES_SEARCH_URL = "https://itunes.apple.com/search"
    RSS_URL = "https://rss.applemarketingtools.com/api/v2/cn/apps"

    RANK_TYPES = ["free", "paid", "grossing", "featured"]
    RANK_LABELS = {
        "free": "免费榜",
        "paid": "付费榜",
        "grossing": "畅销榜",
        "featured": "分类精选榜",
    }

    # App Store 分类映射 (部分常用分类)
    GENRE_MAP = {
        "all": "全部", "6000": "财经", "6001": "天气", "6002": "实用工具",
        "6003": "旅游", "6004": "体育", "6005": "社交", "6006": "参考",
        "6007": "效率", "6008": "健康健美", "6009": "漫画", "6010": "音乐",
        "6011": "视频", "6012": "教育", "6013": "报刊杂志", "6014": " catalogs",
        "6015": "导航", "6016": "医疗", "6017": "图书", "6018": "生活",
        "6019": "贴纸", "6020": "摄影与录像", "6021": "商务",
        "6022": "开发者工具", "6023": "图形与设计", "6024": "购物",
        "6025": "美食佳饮", "6026": "游戏", "7001": "游戏-动作",
        "7002": "游戏-冒险", "7003": "游戏-街机", "7004": "游戏-棋盘",
        "7005": "游戏-卡牌", "7006": "游戏-娱乐场", "7007": "游戏-家庭",
        "7008": "游戏-儿童", "7009": "游戏-音乐", "7010": "游戏-智力",
        "7011": "游戏-竞速", "7012": "游戏-角色扮演", "7013": "游戏-模拟",
        "7014": "游戏-体育", "7015": "游戏-策略", "7016": "游戏-问答",
        "7017": "游戏-文字",
    }

    def __init__(self):
        super().__init__("appstore")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": config.USER_AGENTS[0],
            "Accept": "application/json",
        })

    def crawl_rankings(self) -> list:
        """爬取App Store全部分类榜单 Top10"""
        results = []
        seen = set()

        # 使用 Apple RSS API 获取榜单
        for rank_type in self.RANK_TYPES:
            print(f"  [appstore] 开始爬取: {self.RANK_LABELS.get(rank_type, rank_type)}")
            try:
                records = self._crawl_rss_rank(rank_type)
                for r in records:
                    dedup_key = (r["app_id"], rank_type)
                    if dedup_key not in seen:
                        seen.add(dedup_key)
                        results.append(r)
                print(f"    [{rank_type}] 获取 {len(records)} 条")
            except Exception as e:
                print(f"  [appstore] {rank_type} 异常: {e}")
                continue

        print(f"  [appstore] 共获取榜单数据: {len(results)} 条")
        return results

    def _crawl_rss_rank(self, rank_type: str) -> list:
        """通过 Apple RSS API 获取榜单"""
        results = []
        # RSS API: https://rss.applemarketingtools.com/api/v2/cn/apps/top-free/10.json
        url = f"{self.RSS_URL}/top-{rank_type}/10.json"
        if rank_type == "featured":
            url = f"{self.RSS_URL}/top-free/10.json"

        try:
            resp = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
            if resp.status_code != 200:
                return results

            data = resp.json()
            feed = data.get("feed", {})
            apps = feed.get("results", [])

            for idx, app in enumerate(apps[:config.RANK_PAGE_SIZE]):
                app_id = str(app.get("id", ""))
                if not app_id:
                    continue

                # 分类名称
                genres = app.get("genres", [])
                genre_name = genres[0] if genres else ""

                results.append({
                    "app_id": app_id,
                    "rank": str(idx + 1),
                    "title": app.get("name", ""),
                    "developer": app.get("artistName", ""),
                    "app_url": app.get("url", f"https://apps.apple.com/cn/app/id{app_id}"),
                    "description": app.get("description", ""),
                    "status": "上架",
                    "download_count": "",
                    "rating": "",
                    "category_label": genre_name,
                    "source": "appstore",
                    "cover_url": app.get("artworkUrl100", ""),
                    "rank_type": rank_type,
                    "harmony_tag": "",
                    "is_official_selected": 0,
                    "is_new_ranked": 0,
                    "adapt_type": "",
                    "platform_label": "",
                    "app_rank_dimension": rank_type,
                    "is_editor_choice": 1 if rank_type == "featured" else 0,
                    "is_featured": 1 if rank_type == "featured" else 0,
                    "rank_heat_index": "",
                    "tencent_rating": "",
                    "surge_heat_value": "",
                    "is_star_app": 0,
                    "social_share_heat": "",
                    "rank_growth_weight": "",
                    "track_type": "",
                })

            self.delay(0.5)
        except Exception as e:
            print(f"  [appstore] RSS API 请求失败: {e}")

        return results

    def crawl_app_info(self, app_url: str) -> dict:
        """通过 iTunes Lookup API 获取应用详情"""
        app_id = ""
        m = re.search(r"/id(\d+)", app_url)
        if m:
            app_id = m.group(1)

        if not app_id:
            return {}

        try:
            resp = self.session.get(
                f"{self.ITUNES_LOOKUP_URL}?id={app_id}",
                timeout=config.REQUEST_TIMEOUT,
            )
            if resp.status_code != 200:
                return {}

            data = resp.json()
            results = data.get("results", [])
            if not results:
                return {}

            app = results[0]
            category = app.get("primaryGenreName", "")
            secondary = app.get("genreIds", [])
            secondary_str = self.GENRE_MAP.get(secondary[0], "") if secondary else ""

            return {
                "app_id": app_id,
                "title": app.get("trackName", ""),
                "developer": app.get("artistName", ""),
                "app_url": app.get("trackViewUrl", app_url),
                "intro": app.get("description", ""),
                "category": category,
                "size": app.get("fileSizeBytes", ""),
                "version": app.get("version", ""),
                "update_time": app.get("currentVersionReleaseDate", ""),
                "rating": str(app.get("averageUserRating", "") or ""),
                "rating_count": str(app.get("userRatingCount", "") or ""),
                "download_count": "",
                "source": "appstore",
                "crawl_status": 0,
                "primary_category": category,
                "secondary_category": secondary_str,
                "has_in_app_purchase": 1 if app.get("isVppDeviceBasedLicensing") else 0,
                "purchase_tier": str(app.get("price", 0)),
                "compatible_ios_version": app.get("minimumOsVersion", ""),
                "region_availability": ",".join(app.get("supportedDevices", [])),
                "version_history": "",
                "is_appstore_app": 1,
                "cover_url": app.get("artworkUrl512", app.get("artworkUrl100", "")),
                "cover_path": "",
            }
        except Exception as e:
            print(f"  [appstore] API 获取详情失败: {app_id} - {e}")
            return {}

    def crawl_app_detail(self, app_url: str) -> dict:
        """爬取 App Store 应用详情资源（通过 API 和页面）"""
        app_id = ""
        m = re.search(r"/id(\d+)", app_url)
        if m:
            app_id = m.group(1)

        result = {
            "intro_text": "",
            "changelog_text": "",
            "params_text": "",
            "screenshots": [],
            "extra_info": {
                "privacy": "",
                "permissions": "",
                "supported_devices": "",
                "editorial_notes": "",
            },
        }

        if not app_id:
            return result

        try:
            resp = self.session.get(
                f"{self.ITUNES_LOOKUP_URL}?id={app_id}",
                timeout=config.REQUEST_TIMEOUT,
            )
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                if results:
                    app = results[0]
                    result["intro_text"] = app.get("description", "")
                    result["changelog_text"] = app.get("releaseNotes", "")
                    result["params_text"] = (
                        f"版本: {app.get('version', '')}\n"
                        f"大小: {app.get('fileSizeBytes', '')}\n"
                        f"语言: {app.get('languageCodesISO2A', [])}\n"
                        f"兼容性: {app.get('minimumOsVersion', '')}+\n"
                        f"年龄评级: {app.get('trackContentRating', '')}"
                    )
                    result["extra_info"]["supported_devices"] = ",".join(
                        app.get("supportedDevices", [])
                    )
                    # 截图
                    for key in ["screenshotUrls", "ipadScreenshotUrls"]:
                        screenshots = app.get(key, [])
                        result["screenshots"].extend(screenshots[:5])

            self.delay(0.5)
        except Exception as e:
            print(f"  [appstore] 爬取详情资源失败: {app_id} - {e}")

        return result
