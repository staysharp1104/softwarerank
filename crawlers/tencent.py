"""腾讯应用宝爬虫 (tencent) - 基于实际页面结构重写"""
import re
import time
import json
import requests
import config
from crawlers.base import BaseAppCrawler


class TencentCrawler(BaseAppCrawler):
    """腾讯应用宝爬虫 - 核心平台3 - 基于 sj.qq.com 实际结构"""

    BASE = "https://sj.qq.com"

    # 真实页面URL映射
    RANK_URLS = {
        "comprehensive": {"software": "/popular-app-list", "game": "/hot-game-list"},
        "surge": {"software": "/new-game-list", "game": "/hot-game-list"},
        "new": {"software": "/new-game-list", "game": "/new-game-list"},
        "rating": {"software": "/recommend-list", "game": "/recommend-list"},
        "star": {"software": "/recommend-list", "game": "/recommend-list"},
    }

    RANK_LABELS = {
        "comprehensive": "综合人气榜",
        "surge": "下载飙升榜",
        "new": "新品榜",
        "rating": "用户好评榜",
        "star": "星APP精选榜",
    }
    TRACKS = ["software", "game"]

    def __init__(self):
        super().__init__("tencent")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Referer": self.BASE,
        })

    def _get(self, url):
        """安全GET请求(重试3次)"""
        for retry in range(3):
            try:
                resp = self.session.get(url, timeout=config.REQUEST_TIMEOUT, allow_redirects=True)
                if resp.status_code == 200:
                    return resp.text
            except Exception as e:
                pass
            self.delay(2.0)
        return ""

    def crawl_rankings(self) -> list:
        """爬取应用宝榜单，基于实际页面"""
        results = []
        seen = set()

        for track in self.TRACKS:
            track_label = config.TENCENT_TRACK_LABELS.get(track, track)
            print(f"  [tencent] 赛道: {track_label}")

            for rank_type in self.RANK_LABELS:
                url_path = self.RANK_URLS.get(rank_type, {}).get(track, "")
                if not url_path:
                    continue
                url = f"{self.BASE}{url_path}"
                print(f"    [tencent] {self.RANK_LABELS[rank_type]}")

                html = self._get(url)
                if not html:
                    continue

                apps = self._parse_rank_page(html, rank_type, track)
                if not apps:
                    # 尝试 Selenium
                    if self.safe_get(url):
                        html2 = self._driver.page_source
                        apps = self._parse_rank_page(html2, rank_type, track)
                        self.close_driver()

                for app in apps:
                    key = (app["app_id"], rank_type)
                    if key not in seen:
                        seen.add(key)
                        results.append(app)
                print(f"      -> {len(apps)} 个应用")
                self.delay(1.5)

        print(f"  [tencent] 共获取 {len(results)} 条")
        return results

    def _parse_rank_page(self, html: str, rank_type: str, track: str) -> list:
        """解析榜单页面，提取应用列表"""
        results = []

        # 1. 应用名
        names = re.findall(r'class="[^"]*GameCard_name[^"]*"[^>]*>([^<]+)', html)

        # 2. 排名
        ranks = re.findall(r'class="[^"]*GameCard_rankNumber[^"]*"[^>]*>([^<]+)', html)

        # 3. app_id (从详情链接提取)
        app_ids = re.findall(r'href="/appdetail/([^"\'/]+)"', html)

        # 4. 图标
        icons = re.findall(r'<img[^>]*src="([^"]+)"[^>]*class="[^"]*GameIcon[^"]*"', html)
        if not icons:
            icons = re.findall(r'class="[^"]*GameIcon[^"]*"[^>]*src="([^"]+)"', html)

        # 5. 详情文本(大小/分类)
        details = re.findall(r'class="[^"]*GameCard_detail[^"]*"[^>]*>([^<]+)', html)

        limit = min(config.RANK_PAGE_SIZE, len(names), len(app_ids))
        for i in range(limit):
            app_id = app_ids[i] if i < len(app_ids) else ""
            title = names[i].strip() if i < len(names) else ""

            # **** 关键过滤: 无ID或无名称 = 爬取失效, 跳过 ****
            if not app_id or not title or title == "未知应用":
                continue

            rank_str = ranks[i] if i < len(ranks) else str(i + 1)
            icon = icons[i] if i < len(icons) else ""
            detail_text = details[i] if i < len(details) else ""

            # 从详情文本解析下载量/大小
            download_str = ""
            size_str = ""
            if detail_text:
                m1 = re.search(r'(\d+(?:\.\d+)?[MGT]B?)', detail_text)
                if m1: size_str = m1.group(1)
                m2 = re.search(r'(\d+[万亿]?(?:次)?下载|\d+[万亿]?次)', detail_text)
                if m2: download_str = m2.group(1)

            # 评级推断
            tencent_rating = "B"
            try:
                rn = int(rank_str)
                if rank_type in ("comprehensive", "star"):
                    tencent_rating = "S" if rn <= 3 else ("A" if rn <= 8 else "B")
                elif rank_type == "surge":
                    tencent_rating = "A" if rn <= 5 else "B"
            except: pass

            results.append({
                "app_id": app_id,
                "rank": rank_str,
                "title": title,
                "developer": "",
                "app_url": f"{self.BASE}/appdetail/{app_id}",
                "description": detail_text,
                "status": "上架",
                "download_count": download_str,
                "rating": "",
                "category_label": config.TENCENT_TRACK_LABELS.get(track, track),
                "source": "tencent",
                "cover_url": icon,
                "rank_type": rank_type,
                "harmony_tag": "",
                "is_official_selected": 0,
                "is_new_ranked": 1 if rank_type == "new" else 0,
                "adapt_type": "",
                "platform_label": "",
                "app_rank_dimension": "",
                "is_editor_choice": 0,
                "is_featured": 0,
                "rank_heat_index": "",
                "tencent_rating": tencent_rating,
                "surge_heat_value": download_str,
                "is_star_app": 1 if rank_type in ("star", "rating") else 0,
                "social_share_heat": "",
                "rank_growth_weight": "",
                "track_type": track,
            })

        return results[:config.RANK_PAGE_SIZE]

    def crawl_app_info(self, app_url: str) -> dict:
        if not app_url or "appdetail/" not in app_url:
            return {}
        html = self._get(app_url)
        if not html: return {}
        return self._parse_detail_page(html, app_url)

    def _parse_detail_page(self, html: str, app_url: str = "") -> dict:
        app_id = ""
        m = re.search(r'/appdetail/([^"\'/]+)', app_url)
        if m: app_id = m.group(1)
        if not app_id:
            m2 = re.search(r'/appdetail/([^"\'/]+)', html)
            if m2: app_id = m2.group(1)

        title = ""
        t = re.search(r'<h1[^>]*>([^<]+)', html)
        if t: title = t.group(1).strip()
        if not title:
            titles = re.findall(r'class="[^"]*GameCard_name[^"]*"[^>]*>([^<]+)', html)
            if titles: title = titles[0].strip()

        # 介绍
        descs = re.findall(r'class="[^"]*desc(?:ription)?[^"]*"[^>]*>([^<]+)', html)
        if not descs:
            descs = re.findall(r'class="[^"]*intro[^"]*"[^>]*>([^<]+)', html)
        intro = descs[0].strip() if descs else ""

        # 版本
        version = ""
        v = re.search(r'版本[：:]\s*([^<\s]+)', html)
        if v: version = v.group(1).strip()
        if not version:
            vs = re.findall(r'class="[^"]*version[^"]*"[^>]*>([^<]+)', html)
            if vs: version = vs[0].strip()

        # 大小
        size = ""
        s = re.search(r'大小[：:]\s*([^<\s]+)', html)
        if s: size = s.group(1).strip()

        # 评分
        rating = ""
        r = re.search(r'class="[^"]*(?:rate|rating|star)[^"]*"[^>]*>([^<]+)', html)
        if r: rating = r.group(1).strip()

        # 图标
        cover_url = ""
        c = re.search(r'class="[^"]*GameIcon[^"]*"[^>]*src="([^"]+)"', html)
        if c: cover_url = c.group(1)

        track_type = "game" if any(k in html for k in ['游戏','game','Game']) else "software"

        return {
            "app_id": app_id or "",
            "title": title or "未知应用",
            "developer": "",
            "app_url": app_url,
            "intro": intro,
            "category": config.TENCENT_TRACK_LABELS.get(track_type, track_type),
            "size": size,
            "version": version or "",
            "update_time": "",
            "rating": rating,
            "rating_count": "",
            "download_count": "",
            "source": "tencent",
            "crawl_status": 0,
            "track_type": track_type,
            "weekly_rating": "B",
            "download_growth_rate": "",
            "activity_index": "",
            "official_cert_tags": "",
            "is_tencent_app": 1,
            "cover_url": cover_url,
            "cover_path": "",
        }

    def crawl_app_detail(self, app_url: str) -> dict:
        result = {
            "intro_text": "", "changelog_text": "", "params_text": "",
            "screenshots": [],
            "extra_info": {"rating_desc": "", "hot_comments": "", "platform_cert": ""},
        }
        html = self._get(app_url)
        if not html: return result

        descs = re.findall(r'class="[^"]*desc(?:ription)?[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
        if descs: result["intro_text"] = re.sub(r'<[^>]+>', '', descs[0]).strip()

        screenshots = re.findall(r'<img[^>]*class="[^"]*screenshot[^"]*"[^>]*src="([^"]+)"', html)
        result["screenshots"] = list(set(screenshots))[:10]
        self.delay(0.5)
        return result
