"""鸿蒙赛事专项爬虫 - HDC2026创新奖专题页面深度解析"""
import re
import time
from crawlers.base import BaseAppCrawler
from services.harmony_event_analyzer import *

# 固定获奖赛道分类
AWARD_CATEGORIES = [
    "愉悦感和趣味性",
    "关怀和温度",
    "对鸿蒙技术的创新运用",
    "交互与互动",
    "视觉呈现和设计美学",
]


class HarmonyEventCrawler(BaseAppCrawler):
    """鸿蒙赛事专项爬虫 - HDC2026创新奖专题"""

    BASE = "https://appgallery.huawei.com/substance/detail"

    EVENT_PAGES = {
        "award_2026": {
            "id": "8d673d79c1ec4a67814b2421f153ab8e",
            "name": "2026鸿蒙创新精品应用奖",
            "year": "2026",
            "type": "award",
            "level": "HDC年度精品获奖",
        },
        "finalist_2026": {
            "id": "67a64b10d3f94aeda90cc0b8f07ac98b",
            "name": "2026鸿蒙创新精品应用奖",
            "year": "2026",
            "type": "finalist",
            "level": "HDC入围精品",
        },
    }

    def __init__(self):
        super().__init__("harmonyos")

    def crawl_rankings(self) -> list:
        """爬取赛事页面提取应用名+赛道+官方介绍"""
        results = []
        for key, info in self.EVENT_PAGES.items():
            print(f"  [harmony-event] {info['name']} {info['year']} ({info['type']})")
            try:
                url = f"{self.BASE}?id={info['id']}&source=substanceshare"
                apps = self._crawl_award_page(url, info)
                print(f"    -> {len(apps)} 应用")
                results.extend(apps)
            except Exception as e:
                print(f"    [error] {e}")
        print(f"  [harmony-event] 共 {len(results)} 条")
        return results

    def _crawl_award_page(self, url: str, event_info: dict) -> list:
        """解析获奖/入围页面：赛道+应用名+官方介绍"""
        if not self.safe_get(url):
            return []
        time.sleep(6)
        driver = self._driver
        text = driver.find_element("tag name", "body").text
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        apps_data = {}
        current_category = ""
        is_award = event_info["type"] == "award"

        if is_award:
            # HDC获奖页：赛道+《》名+长介绍
            for i, line in enumerate(lines):
                if line in AWARD_CATEGORIES:
                    current_category = line; continue
                bracket = re.findall(r'《([^》]+)》', line)
                if bracket:
                    an = bracket[0]
                    if an not in apps_data:
                        apps_data[an] = {"name": an, "category": current_category, "intro": ""}
                    for j in range(i + 1, min(i + 6, len(lines))):
                        il = lines[j]
                        if len(il) > 20 and "《" not in il and "查看" not in il:
                            apps_data[an]["intro"] = (apps_data[an]["intro"] + " " + il).strip()
        else:
            # 入围页：短名+描述交替（无《》）
            for i, line in enumerate(lines):
                if "款 App 入围" in line or "应用市场预览" in line:
                    continue
                if 2 <= len(line) <= 15 and line not in ("查看", "安装", "", "入围作品"):
                    # 前一行是描述，跳过
                    if i > 0 and 2 <= len(lines[i - 1]) <= 15 and lines[i - 1] not in ("查看", "安装", ""):
                        pass  # 当前行可能是描述，下行是查看
                    if line not in apps_data and line != "逐星":
                        apps_data[line] = {"name": line, "category": "", "intro": ""}

        # 构建结果
        results = []
        for idx, (_, ad) in enumerate(apps_data.items()):
            award_level = "特等奖" if is_award else "入围精品"
            tags = analyze_harmony_app({"title": ad["name"], "description": ad.get("intro", "")})

            results.append({
                "app_id": f"hm_{event_info['type']}_{idx}_{int(time.time())}",
                "rank": str(idx + 1),
                "title": ad["name"],
                "developer": "",
                "app_url": "",
                "description": ad.get("intro", ""),
                "status": "上架",
                "download_count": "",
                "rating": "",
                "category_label": f"赛事:{event_info['name']}",
                "source": "harmonyos",
                "cover_url": "",
                "rank_type": event_info["type"],
                "harmony_tag": f"[{event_info['name']}] {event_info['level']} 赛道:{ad['category']}",
                "is_official_selected": 1,
                "is_new_ranked": 0,
                "adapt_type": "adapted",
                "platform_label": "harmonyos",
                # 扩展字段
                "impact_level": tags["impact_level"],
                "app_form": tags["app_form"],
                "creative_track": tags["creative_track"],
                "is_comfort_card": tags["is_comfort_card"],
                "event_meta_json": build_event_meta_json(tags),
                "hdc_track": tags["hdc_track"],
                "tech_tags": ",".join(tags["tech_tags"]),
                "is_hdc_app": True,
                "hdc_type": detect_hdc_type(ad["name"], ad.get("intro", "")),
                # 新增HDC字段
                "hdc_award_category": ad["category"],
                "hdc_intro": ad.get("intro", ""),
            })

        return results

    def crawl_app_info(self, app_url: str) -> dict:
        """爬取App详情页"""
        if not app_url or "app/detail" not in app_url:
            return {}
        if not self.safe_get(app_url):
            return {}
        time.sleep(4)
        text = self._driver.find_element("tag name", "body").text
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        title = lines[0] if lines else ""
        return {
            "app_id": "", "title": title, "developer": "",
            "app_url": app_url, "intro": "", "category": "",
            "size": "", "version": "", "update_time": "",
            "rating": "", "rating_count": "", "download_count": "",
            "source": "harmonyos", "crawl_status": 0,
            "adapt_type": "adapted", "scene_adapt_tags": "",
            "official_rank_level": "", "is_harmony_app": 1,
            "cover_url": "", "cover_path": "",
        }

    def crawl_app_detail(self, app_url: str) -> dict:
        return {"intro_text": "", "changelog_text": "", "params_text": "",
                "screenshots": [], "extra_info": {}}
