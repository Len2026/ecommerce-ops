"""通义万相文生图（DashScope 异步任务接口）客户端。

- 配置读 sys_configs.provider_image（base_url / model / timeout / retry）；
- key 只读环境变量 DASHSCOPE_API_KEY；
- 只负责提交、轮询、下载，状态映射与落库由 task_runner 负责；
- 本模块只在 ASSET_MODE=real 且任务类型为 image 时被调用。
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import httpx

from app import config_store
from app.core.config import settings
from app.db import SessionLocal

logger = logging.getLogger("app.asset_provider")

DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com"
DEFAULT_MODEL = "wanx-v1"
DEFAULT_TIMEOUT_SECONDS = 60
MAX_RETRY = 5
MAX_IMAGE_BYTES = 20 * 1024 * 1024
NEGATIVE_PROMPT = "低分辨率, 模糊, 文字乱码, 水印, 变形, 多余肢体"

SUBMIT_PATH = "/api/v1/services/aigc/text2image/image-synthesis"
TASK_PATH = "/api/v1/tasks/{task_id}"


class ImageProviderError(Exception):
    """真实生图服务调用失败（任务落 failed，不抛 502）。"""


def _short(text: str, limit: int = 300) -> str:
    return " ".join(str(text).split())[:limit]


def load_image_config() -> dict:
    with SessionLocal() as db:
        raw = config_store.get_config(
            db,
            config_store.PROVIDER_KEYS["image"],
            config_store.PROVIDER_DEFAULTS["image"],
        )

    api_key = (os.getenv("DASHSCOPE_API_KEY") or "").strip()
    if not api_key:
        raise ImageProviderError("未配置 DASHSCOPE_API_KEY，无法调用真实生图")

    base_url = (raw.get("base_url") or "").strip() or DEFAULT_BASE_URL
    model = (raw.get("model") or "").strip() or DEFAULT_MODEL
    try:
        timeout = int(raw.get("timeout") or 0)
    except (TypeError, ValueError):
        timeout = 0
    if timeout <= 0:
        timeout = DEFAULT_TIMEOUT_SECONDS
    try:
        retry = int(raw.get("retry") or 0)
    except (TypeError, ValueError):
        retry = 0
    return {
        "api_key": api_key,
        "base_url": base_url.rstrip("/"),
        "model": model,
        "timeout": timeout,
        "retry": max(0, min(retry, MAX_RETRY)),
    }


def _request(
    method: str,
    url: str,
    config: dict,
    payload: dict | None = None,
    extra_headers: dict | None = None,
    action: str = "生图服务调用",
) -> dict:
    attempts = 1 + config["retry"]
    headers = {"Authorization": f"Bearer {config['api_key']}"}
    if extra_headers:
        headers.update(extra_headers)
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        try:
            with httpx.Client(timeout=config["timeout"], follow_redirects=True) as client:
                response = client.request(method, url, headers=headers, json=payload)
            if response.status_code == 429 or response.status_code >= 500:
                raise ImageProviderError(
                    f"服务商暂时不可用（HTTP {response.status_code}）：{_short(response.text)}"
                )
            if response.status_code >= 400:
                raise ImageProviderError(
                    f"服务商返回错误（HTTP {response.status_code}）：{_short(response.text)}"
                )
            return response.json()
        except (httpx.HTTPError, ValueError, ImageProviderError) as exc:
            last_error = exc
            logger.warning(
                "wanx action=%s attempt=%d/%d error=%s",
                action, attempt, attempts, type(exc).__name__,
            )
            if attempt >= attempts:
                break
            time.sleep(min(0.5 * (2 ** (attempt - 1)), 3.0))

    raise ImageProviderError(f"{action}失败（已尝试 {attempts} 次）：{_short(str(last_error))}")


def submit_image_task(prompt: str) -> str:
    config = load_image_config()
    url = config["base_url"] + SUBMIT_PATH
    payload = {
        "model": config["model"],
        "input": {"prompt": prompt, "negative_prompt": NEGATIVE_PROMPT},
        "parameters": {"size": "1024*1024", "n": 1},
    }
    data = _request(
        "POST",
        url,
        config,
        payload=payload,
        extra_headers={"X-DashScope-Async": "enable", "Content-Type": "application/json"},
        action="提交生图任务",
    )
    task_id = str((data.get("output") or {}).get("task_id") or "").strip()
    if not task_id:
        raise ImageProviderError(f"提交生图任务未返回 task_id：{_short(str(data))}")
    return task_id


def fetch_image_task(provider_task_id: str) -> dict:
    config = load_image_config()
    url = config["base_url"] + TASK_PATH.format(task_id=provider_task_id)
    data = _request("GET", url, config)
    output = data.get("output") or {}
    status = str(output.get("task_status") or "").upper()
    results = output.get("results") or []
    urls = [
        str(item.get("url"))
        for item in results
        if isinstance(item, dict) and item.get("url")
    ]
    error = output.get("message") or output.get("code") or ""
    return {"status": status, "urls": urls, "error": _short(str(error))}


def download_image(url: str, dest_dir: Path, task_id: int) -> Path:
    config = load_image_config()
    dest_dir.mkdir(parents=True, exist_ok=True)
    suffix = ".png"
    target = dest_dir / f"task{task_id}_{int(time.time() * 1000)}{suffix}"

    total = 0
    try:
        with httpx.Client(timeout=config["timeout"], follow_redirects=True) as client:
            with client.stream("GET", url) as response:
                if response.status_code >= 400:
                    raise ImageProviderError(
                        f"下载生成图片失败（HTTP {response.status_code}）"
                    )
                with target.open("wb") as handle:
                    for chunk in response.iter_bytes():
                        total += len(chunk)
                        if total > MAX_IMAGE_BYTES:
                            raise ImageProviderError("生成图片超过 20MB 限制")
                        handle.write(chunk)
    except Exception:
        if target.exists():
            target.unlink(missing_ok=True)
        raise

    if total == 0:
        target.unlink(missing_ok=True)
        raise ImageProviderError("生成图片内容为空")
    return target


def assets_dir() -> Path:
    return settings.assets_files_dir
