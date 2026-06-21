"""鸿蒙软件库爬虫 (harmonyos) - Selenium驱动+文本解析"""
import re
import time
import json
import config
from crawlers.base import BaseAppCrawler
from services.harmony_event_analyzer import analyze_harmony_app, build_event_meta_json


class HarmonyOSCrawler(BaseAppCrawler):
    """鸿蒙软件库爬虫 - 华为AppGallery"""

    BASE = "https://appgallery.huawei.com"
    RANK_TYPES = ["download", "rating", "new", "selected"]
    RANK_LABELS = {
        "download": "热门下载榜",
        "rating": "口碑评分榜",
        "new": "新品上榜榜",
        "selected": "生态精选榜",
    }
    TAB_MAP = {
        "download": "今日流行",
        "rating": "本周热议",
        "new": "最近更新",
        "selected": "上升最快",
    }

    def __init__(self):
        super().__init__("harmonyos")

    def crawl_rankings(self) -> list:
        results = []
        seen = set()

        if not self.safe_get(self.BASE):
            print("  [harmonyos] 页面加载失败")
            return []
        time.sleep(5)

        for rank_type in self.RANK_TYPES:
            print(f"  [harmonyos] {self.RANK_LABELS[rank_type]}")
            try:
                apps = self._crawl_rank_type(rank_type)
                for a in apps:
                    if a["app_id"] and a["app_id"] not in seen:
                        seen.add(a["app_id"])
                        # 赛事分析后处理
                        tags = analyze_harmony_app(a)
                        a["harmony_tag"] = tags.get("tag_summary", a["harmony_tag"])
                        a["impact_level"] = tags["impact_level"]
                        a["app_form"] = tags["app_form"]
                        a["creative_track"] = tags["creative_track"]
                        a["is_comfort_card"] = tags["is_comfort_card"]
                        a["event_meta_json"] = build_event_meta_json(tags)
                        # HDC字段
                        a["hdc_track"] = tags["hdc_track"]
                        a["tech_tags"] = ",".join(tags["tech_tags"])
                        a["is_hdc_app"] = tags["is_hdc_app"]
                        a["hdc_type"] = tags["hdc_type"]
                        results.append(a)
                print(f"    -> {len(apps)} 条")
            except Exception as e:
                print(f"    [harmonyos] {rank_type}: {e}")
                continue
        print(f"  [harmonyos] 共 {len(results)} 条")
        return results

    def _crawl_rank_type(self, rank_type: str) -> list:
        results = []
        driver = self._driver

        # 导航到排行页
        for label in ["排行", "应用排行", self.TAB_MAP.get(rank_type, "")]:
            if not label: continue
            try:
                el = driver.find_element("xpath", f"//*[contains(text(),'{label}')]")
                el.click()
                time.sleep(2)
            except:
                pass

        # 文本解析
        body_text = driver.find_element("tag name", "body").text
        lines = [l.strip() for l in body_text.split("\n") if l.strip()]
        apps = self._extract_apps(lines)

        # 查找app图标
        imgs = {}
        try:
            for img in driver.find_elements("tag name", "img"):
                alt = (img.get_attribute("alt") or "").strip()
                src = img.get_attribute("src") or ""
                if alt and src and len(alt) < 25:
                    imgs[alt] = src
        except:
            pass

        for i, name in enumerate(apps[:config.RANK_PAGE_SIZE]):
            desc = ""
            try:
                idx = lines.index(name)
                if idx + 1 < len(lines):
                    desc = lines[idx + 1]
            except:
                pass

            is_selected = 1 if rank_type == "selected" else 0
            is_new = 1 if rank_type == "new" else 0

            results.append({
                "app_id": f"hm_{rank_type}_{int(time.time())}_{i+1}",
                "rank": str(i + 1),
                "title": name,
                "developer": "",
                "app_url": "",
                "description": desc,
                "status": "上架",
                "download_count": "",
                "rating": "",
                "category_label": desc or "全部",
                "source": "harmonyos",
                "cover_url": imgs.get(name, ""),
                "rank_type": rank_type,
                "harmony_tag": self.RANK_LABELS.get(rank_type, ""),
                "is_official_selected": is_selected,
                "is_new_ranked": is_new,
                "adapt_type": "adapted",
                "platform_label": "harmonyos",
                # 赛事扩展字段
                "impact_level": "C",
                "app_form": "native",
                "creative_track": "",
                "is_comfort_card": False,
                "event_meta_json": "",
                # HDC2026扩展
                "hdc_track": "",
                "tech_tags": "",
                "is_hdc_app": False,
                "hdc_type": "",
                # 苹果/腾讯字段
                "app_rank_dimension": "",
                "is_editor_choice": 0,
                "is_featured": 0,
                "rank_heat_index": "",
                "tencent_rating": "",
                "surge_heat_value": "",
                "is_star_app": 0,
                "social_share_heat": "",
                "rank_growth_weight": "",
                "track_type": "",
            })
        return results

    def _extract_apps(self, lines: list) -> list:
        """从页面文本提取有效应用名"""
        skip = {
            "安装", "打开", "取消", "推荐", "应用", "游戏", "排行",
            "下载客户端", "查看更多", "相关推荐", "同意", "应用市场",
            "应用排行", "游戏排行", "今日流行", "上升最快", "本周热议", "最近更新",
            "温馨提示", "隐私政策", "未知应用",
            "应用排行游戏排行", "今日流行上升最快本周热议最近更新",
        }
        # 类别词(非应用名)
        category_words = {
            "聊天", "视频", "短视频", "商城", "音乐", "地图", "新闻",
            "工具", "浏览器", "电子书", "社区", "办公软件", "有声读物",
            "本地生活", "天", "优惠",
        }
        apps = []
        for line in lines:
            line = line.strip()
            if not line or len(line) < 2 or len(line) > 25:
                continue
            if line in skip or line.isdigit() or line.startswith("http"):
                continue
            if line in category_words:
                continue
            if any(k in line for k in ["版权所有", "ICP", "许可证", "举报", "cookie", "华为", "用户协议", "苏网"]):
                continue
            # 跳过描述性句子(含中文标点)
            if any(p in line for p in ["，", "。", "！", "？", "、", "；", "：", "…"]):
                continue
            # 跳过明显是描述的行
            if any(k in line for k in ["的", "了", "在", "是", "让", "为", "看", "领", "搜", "免",
                                        "记录", "拥抱", "又好", "亿", "万", "百", "海量", "全场",
                                        "电子", "中国", "随时"]):
                continue
            apps.append(line)

        # 去重保留顺序
        seen = set()
        result = []
        for a in apps:
            if a not in seen:
                seen.add(a)
                result.append(a)
        return result

    def crawl_app_info(self, app_url: str) -> dict:
        if not app_url:
            return {}
        if not self.safe_get(app_url):
            return {}
        time.sleep(3)
        text = self._driver.find_element("tag name", "body").text
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        title = lines[0] if lines else ""
        desc = ""
        for l in lines:
            if len(l) > 20: desc = l; break
        return {
            "app_id": "", "title": title, "developer": "",
            "app_url": app_url, "intro": desc, "category": "",
            "size": "", "version": "", "update_time": "",
            "rating": "", "rating_count": "", "download_count": "",
            "source": "harmonyos", "crawl_status": 0,
            "adapt_type": "adapted", "scene_adapt_tags": "",
            "official_rank_level": "", "is_harmony_app": 1,
            "cover_url": "", "cover_path": "",
        }

    def crawl_app_detail(self, app_url: str) -> dict:
        result = {"intro_text":"","changelog_text":"","params_text":"",
                  "screenshots":[],"extra_info":{"devices":"","permissions":"","ecosystem_features":""}}
        if not app_url: return result
        if not self.safe_get(app_url): return result
        time.sleep(3)
        for line in self._driver.find_element("tag name","body").text.split("\n"):
            if len(line.strip()) > 30:
                result["intro_text"] = line.strip()
                break
        return result
