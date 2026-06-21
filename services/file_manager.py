"""文件管理服务 - 软件详情文本存储、截图/图标下载"""
import os
import json
import requests
from typing import Optional
import config


def ensure_dirs():
    """确保所有数据目录存在"""
    for d in [config.DETAILS_DIR, config.SCREENSHOTS_DIR, config.ICONS_DIR]:
        os.makedirs(d, exist_ok=True)


def app_detail_dir(app_id: str) -> str:
    """获取软件详情存储目录 (按 app_id 前2位建子目录)"""
    sub = app_id[:2] if len(app_id) >= 2 else "00"
    path = os.path.join(config.DETAILS_DIR, sub, app_id)
    os.makedirs(path, exist_ok=True)
    return path


def save_detail_text(app_id: str, detail_type: str, content: str) -> dict:
    """
    保存软件详情文本到本地文件
    返回: {file_path, file_size} (相对data目录的路径)
    """
    detail_dir = app_detail_dir(app_id)
    filename = f"{detail_type}.txt"
    filepath = os.path.join(detail_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content.strip())
    size = os.path.getsize(filepath)
    rel_path = os.path.relpath(filepath, config.DATA_DIR)
    return {"file_path": rel_path, "file_size": size}


def read_detail_content(rel_path: str) -> str:
    """读取详情文件内容"""
    full_path = os.path.join(config.DATA_DIR, rel_path)
    if not os.path.exists(full_path):
        return ""
    with open(full_path, "r", encoding="utf-8") as f:
        return f.read()


def download_icon(url: str, app_id: str, source: str) -> Optional[str]:
    """下载软件图标，返回本地相对路径"""
    if not url:
        return None
    ext = os.path.splitext(url.split("?")[0].split("#")[0])[1] or ".png"
    if not ext or len(ext) > 5:
        ext = ".png"
    filename = f"{source}_{app_id}{ext}"
    save_dir = os.path.join(config.ICONS_DIR, source)
    os.makedirs(save_dir, exist_ok=True)
    filepath = os.path.join(save_dir, filename)
    if os.path.exists(filepath):
        return os.path.relpath(filepath, config.DATA_DIR)
    try:
        headers = {"User-Agent": config.USER_AGENTS[0]}
        r = requests.get(url, timeout=15, headers=headers)
        if r.status_code == 200:
            with open(filepath, "wb") as f:
                f.write(r.content)
            return os.path.relpath(filepath, config.DATA_DIR)
    except Exception as e:
        print(f"[FILE] 图标下载失败 {url}: {e}")
    return None


def download_screenshot(url: str, app_id: str, index: int) -> Optional[str]:
    """下载软件截图，返回本地相对路径"""
    if not url:
        return None
    ext = os.path.splitext(url.split("?")[0].split("#")[0])[1] or ".jpg"
    if not ext or len(ext) > 5:
        ext = ".jpg"
    filename = f"{app_id}_{index:02d}{ext}"
    save_dir = os.path.join(config.SCREENSHOTS_DIR, app_id[:2], app_id)
    os.makedirs(save_dir, exist_ok=True)
    filepath = os.path.join(save_dir, filename)
    if os.path.exists(filepath):
        return os.path.relpath(filepath, config.DATA_DIR)
    try:
        headers = {"User-Agent": config.USER_AGENTS[0]}
        r = requests.get(url, timeout=15, headers=headers)
        if r.status_code == 200:
            with open(filepath, "wb") as f:
                f.write(r.content)
            return os.path.relpath(filepath, config.DATA_DIR)
    except Exception as e:
        print(f"[FILE] 截图下载失败 {url}: {e}")
    return None
