"""三大应用商店首页分类爬虫 - 鸿蒙Featured/苹果App Store/腾讯应用宝"""
import re
import time
import requests
import config
from crawlers.base import BaseAppCrawler


class HarmonyHomeCrawler(BaseAppCrawler):
    """鸿蒙AppGallery Featured 首页精选爬虫"""

    URL = "https://appgallery.huawei.com/Featured"

    def __init__(self):
        super().__init__("harmonyos")

    def crawl(self) -> list:
        """爬取鸿蒙首页精选"""
        results = []
        if not self.safe_get(self.URL):
            print("  [harmony-featured] 页面加载失败")
            return results
        time.sleep(6)
    
        text = self._driver.find_element("tag name", "body").text
        lines = [l.strip() for l in text.split("\n") if l.strip()]
    
        # 特征：应用名在"查看更多"或"精品应用/精品新游"等标题之后
        current_cat = "精品推荐"
        seen = set()
        app_count = 0
        skip_words = {"查看更多", "查看", "安装", "打开", "推荐", "应用", "游戏", "排行",
                       "同意", "应用市场", "下载客户端", "温馨提示", "隐私政策"}
    
        for i, line in enumerate(lines):
            # 识别分类标题
            if line in ["精品应用", "精品新游", "新品", "社交", "娱乐", "购物", "生活工具", "教育", "游戏"]:
                current_cat = line
                continue
    
            # 应用名为2-8字符、不在跳过列表、非分类标题
            if 2 <= len(line) <= 10 and line not in skip_words:
                if line not in seen and not any(k in line for k in ["cookie", "ICP", "许可证", "版权所有"]):
                    seen.add(line)
                    app_count += 1
                    results.append(self._make_record(line, "", current_cat, app_count))

        print(f"  [harmony-featured] {len(results)} 个应用")
        return results

    def _make_record(self, name: str, desc: str, category: str, idx: int) -> dict:
        return {
            "app_id": f"hm_featured_{idx}_{int(time.time())}",
            "rank": "0", "title": name, "developer": "", "app_url": "",
            "description": desc, "status": "上架", "download_count": "",
            "rating": "", "category_label": category,
            "source": "harmonyos", "cover_url": "", "rank_type": "featured",
            "harmony_tag": "[首页精选]", "is_official_selected": 0,
            "is_new_ranked": 0, "adapt_type": "adapted", "platform_label": "harmonyos",
            "app_rank_dimension": "", "is_editor_choice": 0, "is_featured": 0,
            "rank_heat_index": "", "tencent_rating": "", "surge_heat_value": "",
            "is_star_app": 0, "social_share_heat": "", "rank_growth_weight": "",
            "track_type": "",
        }

    def crawl_rankings(self) -> list: return self.crawl()
    def crawl_app_info(self, app_url): return {}
    def crawl_app_detail(self, app_url): return {"intro_text":"","changelog_text":"","params_text":"","screenshots":[],"extra_info":{}}


class AppleHomeCrawler(BaseAppCrawler):
    """苹果App Store首页爬虫 - 使用RSS API"""

    RSS_URL = "https://rss.applemarketingtools.com/api/v2/cn/apps/top-free/10/apps.json"

    def __init__(self):
        super().__init__("appstore")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.USER_AGENTS[0]})

    def crawl(self) -> list:
        results = []
        try:
            resp = self.session.get(self.RSS_URL, timeout=config.REQUEST_TIMEOUT)
            if resp.status_code != 200:
                return results
            data = resp.json()
            apps = data.get("feed", {}).get("results", [])
            for a in apps:
                results.append({
                    "app_id": str(a.get("id", "")), "rank": "0",
                    "title": a.get("name", ""),
                    "developer": a.get("artistName", ""),
                    "app_url": a.get("url", f"https://apps.apple.com/cn/app/id{a.get('id','')}"),
                    "description": "", "status": "上架",
                    "download_count": "", "rating": "",
                    "category_label": "iOS免费排行",
                    "source": "appstore",
                    "cover_url": a.get("artworkUrl100", ""),
                    "rank_type": "featured",
                    "harmony_tag": "[首页精选]",
                    "is_official_selected": 0, "is_new_ranked": 0,
                    "adapt_type": "", "platform_label": "",
                    "app_rank_dimension": "free",
                    "is_editor_choice": 0, "is_featured": 0,
                    "rank_heat_index": "", "tencent_rating": "",
                    "surge_heat_value": "", "is_star_app": 0,
                    "social_share_heat": "", "rank_growth_weight": "",
                    "track_type": "",
                })
        except Exception as e:
            print(f"  [apple-featured] 错误: {e}")
        print(f"  [apple-featured] {len(results)} 个应用")
        return results

    def crawl_rankings(self) -> list: return self.crawl()
    def crawl_app_info(self, app_url): return {}
    def crawl_app_detail(self, app_url): return {"intro_text":"","changelog_text":"","params_text":"","screenshots":[],"extra_info":{}}


class TencentHomeCrawler(BaseAppCrawler):
    """腾讯应用宝PC首页爬虫"""

    URL = "https://sj.qq.com"

    def __init__(self):
        super().__init__("tencent")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.USER_AGENTS[0]})

    def crawl(self) -> list:
        results = []
        try:
            resp = self.session.get(self.URL, timeout=config.REQUEST_TIMEOUT)
            if resp.status_code != 200:
                return results
            html = resp.text

            # 复用tencent爬虫的名字提取
            names = re.findall(r'class="[^"]*GameCard_name[^"]*"[^>]*>([^<]+)', html)
            icons = re.findall(r'class="[^"]*GameIcon[^"]*"[^>]*src="([^"]+)"', html)
            app_ids = re.findall(r'href="/appdetail/([^"\'/]+)"', html)

            seen = set()
            limit = min(len(names), len(app_ids), 30)
            for i in range(limit):
                app_id = app_ids[i]
                if app_id not in seen:
                    seen.add(app_id)
                    results.append({
                        "app_id": app_id, "rank": "0",
                        "title": names[i].strip() if i < len(names) else "",
                        "developer": "", "app_url": f"https://sj.qq.com/appdetail/{app_id}",
                        "description": "", "status": "上架",
                        "download_count": "", "rating": "",
                        "category_label": "应用宝首页",
                        "source": "tencent", "cover_url": icons[i] if i < len(icons) else "",
                        "rank_type": "featured",
                        "harmony_tag": "[首页精选]",
                        "is_official_selected": 0, "is_new_ranked": 0,
                        "adapt_type": "", "platform_label": "",
                        "app_rank_dimension": "", "is_editor_choice": 0,
                        "is_featured": 0, "rank_heat_index": "",
                        "tencent_rating": "", "surge_heat_value": "",
                        "is_star_app": 0, "social_share_heat": "",
                        "rank_growth_weight": "", "track_type": "",
                    })

        except Exception as e:
            print(f"  [tencent-featured] 错误: {e}")

        print(f"  [tencent-featured] {len(results)} 个应用")
        return results

    def crawl_rankings(self) -> list: return self.crawl()
    def crawl_app_info(self, app_url): return {}
    def crawl_app_detail(self, app_url): return {"intro_text":"","changelog_text":"","params_text":"","screenshots":[],"extra_info":{}}


def crawl_all() -> list:
    """统一入口：按鸿蒙>苹果>腾讯顺序执行"""
    results = []
    print("\n=== 首页分类爬取 ===")
    for name, cls in [("harmonyos", HarmonyHomeCrawler), ("appstore", AppleHomeCrawler), ("tencent", TencentHomeCrawler)]:
        print(f"\n--- {config.PLATFORM_LABELS.get(name, name)} ---")
        try:
            c = cls()
            apps = c.crawl()
            if hasattr(c, "_driver") and c._driver:
                c.close_driver()
            results.extend(apps)
        except Exception as e:
            print(f"  [ERROR] {e}")
    print(f"\n首页分类爬取完成: {len(results)} 个应用")
    return results
