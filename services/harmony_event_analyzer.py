"""鸿蒙赛事精品应用分析引擎 - 赛事识别/形态分类/影响力分级"""
import re
import json

# ============================================================
# 赛事关键词库
# ============================================================
EVENT_KEYWORDS = {
    "HarmonyOS年度创新赛": ["创新赛", "鸿蒙创新", "HarmonyOS创新", "年度创新"],
    "鸿蒙高校创新赛": ["高校赛", "学生赛", "校园创新", "高校创新"],
    "HDC精品评选": ["HDC", "年度精品", "开发者大会", "HDC大会"],
    "鸿蒙极客马拉松": ["极客", "马拉松", "Hackathon", "黑客马拉松"],
    "行业专项赛事": ["行业创新", "垂直领域", "专项赛"],
}

AWARD_LEVELS = ["特等奖", "一等奖", "二等奖", "三等奖", "创意奖", "人气奖", "入围精品"]

# ============================================================
# 应用形态/赛道关键词库
# ============================================================
CARD_KEYWORDS = {
    "widget": ["卡片", "元服务", "桌面", "widget", "服务卡片"],
    "lightweight": ["轻量", "快应用", "免安装", "即用"],
}

CREATIVE_TRACK_KEYWORDS = {
    "解压治愈": ["解压", "治愈", "佛系", "木鱼", "冥想", "放松", "白噪音", "助眠"],
    "诗词文化": ["诗词", "国学", "书法", "文化", "古诗", "文言"],
    "桌面创意": ["桌面", "创意", "装扮", "主题", "壁纸", "小组件"],
    "情绪打卡": ["情绪", "打卡", "日记", "正念", "心情", "记录"],
    "养生正念": ["养生", "健康", "睡眠", "呼吸", "冥想", "瑜伽"],
}

# ============================================================
# 敲木鱼同类应用识别库
# ============================================================
COMFORT_CARD_APPS = [
    "轻木鱼", "敲木鱼", "朋克养生", "西窗烛",
    "诗词盲盒", "闪光桌面", "佛系青年", "冥想指南",
    "电子木鱼", "木鱼", "白噪音", "解压神器",
]

# ============================================================
# 下载量阈值
# ============================================================
DOWNLOAD_THRESHOLDS = {
    "S": 10000000,    # 1000万+
    "A": 5000000,     # 500万+
    "B": 3000000,     # 300万+
    "C": 1000000,     # 100万+
}


def compute_impact_level(downloads: str) -> str:
    """根据下载量计算影响力等级 S/A/B/C"""
    if not downloads:
        return "C"
    # 提取数字
    num = _parse_download_count(downloads)
    if num >= DOWNLOAD_THRESHOLDS["S"]:
        return "S"
    elif num >= DOWNLOAD_THRESHOLDS["A"]:
        return "A"
    elif num >= DOWNLOAD_THRESHOLDS["B"]:
        return "B"
    else:
        return "C"


def _parse_download_count(downloads: str) -> int:
    """解析下载量字符串为整数"""
    if not downloads:
        return 0
    downloads = downloads.replace(",", "").replace(" ", "")
    # 处理"万"单位
    if "万" in downloads:
        m = re.search(r'(\d+(?:\.\d+)?)', downloads)
        if m:
            return int(float(m.group(1)) * 10000)
    # 处理"亿"单位
    if "亿" in downloads:
        m = re.search(r'(\d+(?:\.\d+)?)', downloads)
        if m:
            return int(float(m.group(1)) * 100000000)
    # 纯数字
    m = re.search(r'(\d+)', downloads)
    if m:
        return int(m.group(1))
    return 0


def detect_event_tags(title: str, desc: str = "", category: str = "") -> dict:
    """从应用标题/描述/分类中识别赛事标签"""
    text = f"{title} {desc} {category}"
    result = {"event_name": "", "award_level": "", "award_year": ""}

    # 匹配赛事
    for event_name, keywords in EVENT_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                result["event_name"] = event_name
                break
        if result["event_name"]:
            break

    # 匹配奖项等级
    for level in AWARD_LEVELS:
        if level in text:
            result["award_level"] = level
            break

    # 匹配年份
    year_m = re.search(r'(20\d{2})', text)
    if year_m:
        result["award_year"] = year_m.group(1)

    return result


def detect_app_form(title: str, desc: str = "") -> str:
    """检测应用形态: native/widget/lightweight"""
    text = f"{title} {desc}"
    for form, keywords in CARD_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return form
    return "native"


def detect_creative_track(title: str, desc: str = "") -> str:
    """检测创意赛道分类"""
    text = f"{title} {desc}"
    for track, keywords in CREATIVE_TRACK_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return track
    return ""


def is_comfort_card_app(title: str) -> bool:
    """判断是否敲木鱼同类治愈卡片应用"""
    for name in COMFORT_CARD_APPS:
        if name in title or title in name:
            return True
    return False


def analyze_harmony_app(app_data: dict) -> dict:
    """分析鸿蒙应用，返回赛事/形态/影响力标签"""
    title = app_data.get("title", "")
    desc = app_data.get("description", "")
    category = app_data.get("category_label", "")
    downloads = app_data.get("download_count", "")

    # 赛事识别
    event_tags = detect_event_tags(title, desc, category)

    # 应用形态
    app_form = detect_app_form(title, desc)

    # 创意赛道
    creative_track = detect_creative_track(title, desc)

    # 影响力分级
    impact_level = compute_impact_level(downloads)

    # 治愈卡片判定
    is_comfort = is_comfort_card_app(title)

    # HDC小而美检测
    hdc_track = detect_hdc_track(title, desc)
    tech_tags = detect_tech_tags(title, desc)
    is_hdc = is_hdc_star_app(title, desc)
    hdc_type = detect_hdc_type(title, desc)

    # 构建结果
    tags = {
        "event_name": event_tags["event_name"],
        "award_level": event_tags["award_level"],
        "award_year": event_tags["award_year"],
        "app_form": app_form,
        "creative_track": creative_track,
        "impact_level": impact_level,
        "is_comfort_card": is_comfort,
        "is_annual_finalist": bool(event_tags["event_name"]),
        "is_official_recommended": bool(event_tags["event_name"]) or bool(app_data.get("is_official_selected")),
        # HDC2026扩展
        "hdc_track": hdc_track,
        "tech_tags": tech_tags,
        "is_hdc_app": is_hdc,
        "hdc_type": hdc_type,
    }

    # 标注摘要到 harmony_tag (短文本)
    summary_parts = []
    if event_tags["event_name"]:
        summary_parts.append(f"[{event_tags['event_name']}]")
    if event_tags["award_level"]:
        summary_parts.append(event_tags["award_level"])
    summary_parts.append(f"影响力{impact_level}级")
    if app_form != "native":
        summary_parts.append(f"形态:{app_form}")
    if creative_track:
        summary_parts.append(creative_track)
    if is_comfort:
        summary_parts.append("[治愈卡片]")
    if is_hdc:
        summary_parts.append("[HDC小而美]")

    tags["tag_summary"] = " ".join(summary_parts) if summary_parts else ""
    return tags


def build_event_meta_json(tags: dict) -> str:
    """构建赛事元数据JSON字符串"""
    meta = {
        "event_name": tags.get("event_name", ""),
        "award_level": tags.get("award_level", ""),
        "award_year": tags.get("award_year", ""),
        "app_form": tags.get("app_form", "native"),
        "creative_track": tags.get("creative_track", ""),
        "impact_level": tags.get("impact_level", "C"),
        "is_comfort_card": tags.get("is_comfort_card", False),
        "is_annual_finalist": tags.get("is_annual_finalist", False),
        "is_official_recommended": tags.get("is_official_recommended", False),
        # HDC2026
        "hdc_track": tags.get("hdc_track", ""),
        "tech_tags": tags.get("tech_tags", []),
        "is_hdc_app": tags.get("is_hdc_app", False),
        "hdc_type": tags.get("hdc_type", ""),
    }
    return json.dumps(meta, ensure_ascii=False)


# ============================================================
# HDC2026 小而美应用识别
# ============================================================

HDC_TRACK_KEYWORDS = {
    "情绪治愈": ["解压","治愈","佛系","木鱼","冥想","白噪音","情绪","盲盒","正念","陪伴","心情"],
    "场景化效率": ["外卖","快递","出行","办公","多端","场景","智能","快捷","生活服务"],
    "技术创新": ["3D","AIGC","AI","端侧","物理交互","空间","渲染","创新","引擎","引擎"],
    "校园&生活关怀": ["校园","学生","职场","家庭","健康","暖心","工具","轻量","教育","学习"],
}

HDC_TYPE_KEYWORDS = {
    "star": ["星光大道","小而美","HDC2026","HDC 2026"],
    "finalist": ["创新入围","决赛","入围","提名"],
    "official": ["官方精品","官方推荐","精品应用"],
}

TECH_TAG_KEYWORDS = {
    "AIGC": ["AIGC","AI生成","智能生成","大模型","LLM","生成式"],
    "3D": ["3D","三维","空间","渲染","建模"],
    "多端协同": ["多端","协同","跨设备","分布式","流转"],
    "场景感知": ["场景","感知","位置","智能识别","环境"],
}

# HDC星光大道标识应用（可增量补充）
HDC_STAR_APPS = [
    "轻木鱼", "轻木鱼2.0", "朋克养生", "治愈白噪音",
    "心情盲盒Pro", "西窗烛", "闪光桌面", "佛系青年",
    "冥想指南", "电子木鱼",
]


def detect_hdc_track(title: str, desc: str = "") -> str:
    """识别HDC四大赛道"""
    text = f"{title} {desc}"
    # 优先匹配已有创意赛道
    existing = detect_creative_track(title, desc)
    if existing:
        # 映射到HDC赛道
        track_map = {
            "解压治愈": "情绪治愈",
            "诗词文化": "情绪治愈",
            "桌面创意": "情绪治愈",
            "情绪打卡": "情绪治愈",
            "养生正念": "情绪治愈",
        }
        return track_map.get(existing, existing)
    # HDC赛道关键词匹配
    for track, keywords in HDC_TRACK_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return track
    return ""


def detect_tech_tags(title: str, desc: str = "") -> list:
    """识别技术标签，返回标签列表"""
    text = f"{title} {desc}"
    tags = []
    for tag, keywords in TECH_TAG_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                tags.append(tag)
                break
    return tags


def is_hdc_star_app(title: str, desc: str = "") -> bool:
    """判断是否HDC小而美/星光大道应用"""
    text = f"{title} {desc}"
    # 检查官方名称
    for name in HDC_STAR_APPS:
        if name in title or title in name:
            return True
    # 检查HDC关键词
    for keywords in HDC_TYPE_KEYWORDS.values():
        for kw in keywords:
            if kw in text:
                return True
    return False


def detect_hdc_type(title: str, desc: str = "") -> str:
    """检测HDC类型: star/finalist/official/"""
    text = f"{title} {desc}"
    for hdc_type, keywords in HDC_TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return hdc_type
    return ""
