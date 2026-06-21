"""全局配置 - 三大核心平台 + 第三方拓展"""
import os

# ==================== 路径配置 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DETAILS_DIR = os.path.join(DATA_DIR, "details")
SCREENSHOTS_DIR = os.path.join(DATA_DIR, "screenshots")
ICONS_DIR = os.path.join(DATA_DIR, "icons")

# ==================== 爬取行为配置 ====================
RANK_PAGE_SIZE = 10          # 每个分类/榜单抓取前 N 名
MAX_RANK_PAGES = 2           # 最大分页深度
REQUEST_TIMEOUT = 30         # 请求超时(秒)
SELENIUM_TIMEOUT = 30        # Selenium 超时
PAGE_LOAD_DELAY = 2          # 页面加载等待(秒)
BETWEEN_APP_DELAY = 1.5      # 应用间请求间隔(秒)
BETWEEN_CATEGORY_DELAY = 2.0 # 分类间间隔(秒)
MAX_RETRIES = 3              # 最大重试次数
RETRY_INTERVAL = 300         # 重试间隔(秒)

# ==================== 三核心平台定义 ====================
CORE_PLATFORMS = ["harmonyos", "appstore", "tencent"]

PLATFORM_LABELS = {
    "harmonyos": "鸿蒙软件库",
    "appstore": "苹果App Store",
    "tencent": "腾讯应用宝",
}

PLATFORM_PRIORITY_VALUES = {
    "harmonyos": 100,
    "appstore": 95,
    "tencent": 90,
}

# ==================== 任务优先级 ====================
TASK_PRIORITY = {
    "crawl_rank": 100,
    "software_rank_weekly_refresh": 95,
    "crawl_app_info": 80,
    "crawl_app_detail": 60,
    "download_icon": 40,
}

# ==================== 榜单类型映射 ====================
RANK_TYPES = {
    "harmonyos": ["download", "rating", "new", "selected"],
    "appstore": ["free", "paid", "grossing", "featured"],
    "tencent": ["comprehensive", "surge", "new", "rating", "star"],
}

RANK_TYPE_LABELS = {
    "download": "热门下载榜",
    "rating": "口碑评分榜",
    "new": "新品上榜榜",
    "selected": "生态精选榜",
    "free": "免费榜",
    "paid": "付费榜",
    "grossing": "畅销榜",
    "featured": "分类精选榜",
    "comprehensive": "综合人气榜",
    "surge": "下载飙升榜",
    "star": "星APP精选榜",
}

# 腾讯赛道
TENCENT_TRACKS = ["software", "game"]
TENCENT_TRACK_LABELS = {"software": "软件", "game": "游戏"}

# ==================== 状态码 ====================
CRAWL_STATUS_PENDING = 0
CRAWL_STATUS_RUNNING = 1
CRAWL_STATUS_DONE = 2
CRAWL_STATUS_FAILED = 3

TASK_STATUS_PENDING = 0
TASK_STATUS_RUNNING = 1
TASK_STATUS_SUCCESS = 2
TASK_STATUS_FAILED = 3

DETAIL_STATUS_PENDING = 0
DETAIL_STATUS_DONE = 1
DETAIL_STATUS_SKIPPED = 2

# ==================== User-Agent 池 ====================
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
]
