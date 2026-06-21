"""爬虫基类 - Selenium+Requests 混合驱动，三核心平台通用"""
import time
import random
import config
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.service import Service

CHROMEDRIVER_PATH = "/Users/qianxuyang/PycharmProjects/pythonProject1/chromedriver"


class BaseAppCrawler:
    """软件爬虫基类 - 提供 Selenium 驱动管理、通用请求工具"""

    def __init__(self, source: str):
        self.source = source
        self._driver = None

    # ---------- Selenium 驱动 ----------

    def get_driver(self) -> webdriver.Chrome:
        if self._driver is not None:
            return self._driver
        opts = Options()
        opts.add_argument("--headless=new")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument(f"user-agent={random.choice(config.USER_AGENTS)}")
        opts.add_argument("--window-size=1920,1080")
        opts.add_experimental_option("excludeSwitches", ["enable-logging"])
        service = Service(executable_path=CHROMEDRIVER_PATH)
        self._driver = webdriver.Chrome(service=service, options=opts)
        self._driver.set_page_load_timeout(config.SELENIUM_TIMEOUT)
        return self._driver

    def close_driver(self):
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None

    def safe_get(self, url: str) -> bool:
        driver = self.get_driver()
        try:
            driver.get(url)
            time.sleep(config.PAGE_LOAD_DELAY)
            return True
        except TimeoutException:
            print(f"  [WARN] 页面加载超时: {url}")
            return False
        except WebDriverException as e:
            print(f"  [WARN] 页面加载失败: {e}")
            return False

    def wait_element(self, by, value, timeout=10):
        try:
            return WebDriverWait(self._driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
        except TimeoutException:
            return None

    def wait_elements(self, by, value, timeout=10):
        try:
            return WebDriverWait(self._driver, timeout).until(
                EC.presence_of_all_elements_located((by, value))
            )
        except TimeoutException:
            return []

    # ---------- 通用工具 ----------

    def delay(self, base: float = None):
        """随机延迟避免反爬"""
        sec = base or config.BETWEEN_APP_DELAY
        time.sleep(sec * random.uniform(0.8, 1.5))

    def extra_delay(self):
        """更长的延迟（用于风控严格的平台）"""
        time.sleep(random.uniform(2.0, 5.0))

    # ---------- 子类接口 ----------

    def crawl_rankings(self) -> list:
        """
        爬取各分类榜单 Top10
        返回:
        [{app_id, rank, title, developer, app_url, description, status,
          download_count, rating, category_label, cover_url, source,
          rank_type, harmony_tag, ..., tencent_rating, ..., track_type}]
        """
        raise NotImplementedError

    def crawl_app_info(self, app_url: str) -> dict:
        """
        爬取软件主信息
        返回: {app_id, title, developer, intro, category, size, version,
               update_time, rating, rating_count, download_count,
               cover_url, app_url, ...平台专属字段}
        """
        raise NotImplementedError

    def crawl_app_detail(self, app_url: str) -> dict:
        """
        爬取软件详情资源
        返回: {intro_text, changelog_text, params_text,
               screenshots: [url, ...],
               extra_info: {platform specific}}
        """
        raise NotImplementedError
