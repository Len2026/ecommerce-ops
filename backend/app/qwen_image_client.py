"""通义千问 qwen-image 同步生图客户端。

与万相异步接口的区别：
- 同步接口直接返回图片地址，没有服务商任务 id（runner 用 request_id 存 provider_task_id 便于排查）；
- 429 / 5xx / 网络错误按配置 retry 重试；4xx 或响应无图片地址立即抛错（不重试）。

配置与万相同源：sys_configs.provider_image + 环境变量 DASHSCOPE_API_KEY。
"""

from __future__ import annotations

import logging
import time

import httpx

from app.wanx_client import ImageProviderError, load_image_config

logger = logging.getLogger("app.asset_provider")

ENDPOINT = "/api/v1/services/aigc/multimodal-generation/generation"


def _short(text: str, limit: int = 300) -> str:
    return " ".join(str(text).split())[:limit]


def _extract_image_url(data: dict) -> str | None:
    output = data.get("output") or {}
    choices = output.get("choices") or []
    for choice in choices:
        message = choice.get("message") or {}
        content = message.get("content")
        if isinstance(content, dict):
            content = [content]
        if not isinstance(content, list):
            continue
        for item in content:
            if isinstance(item, dict):
                image = item.get("image")
                if isinstance(image, str) and image.strip():
                    return image.strip()
            elif isinstance(item, str) and item.startswith("http"):
                return item
    return None


def generate_image(prompt: str) -> dict:
    """同步生成一张图片，返回 {"image_url": str, "request_id": str}。"""
    config = load_image_config()
    url = config["base_url"] + ENDPOINT
    payload = {
        "model": config["model"],
        "input": {"messages": [{"role": "user", "content": [{"text": prompt}]}]},
        "parameters": {"size": "1024*1024", "n": 1},
    }
    headers = {
        "Authorization": f"Bearer {config['api_key']}",
        "Content-Type": "application/json",
    }
    attempts = 1 + config["retry"]
    last_error: ImageProviderError | None = None

    for attempt in range(1, attempts + 1):
        response: httpx.Response | None = None
        try:
            with httpx.Client(timeout=config["timeout"], follow_redirects=True) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            last_error = ImageProviderError(f"qwen-image 网络错误：{_short(str(exc))}")
        else:
            status = response.status_code
            if status == 429 or status >= 500:
                last_error = ImageProviderError(
                    f"qwen-image 服务暂时不可用（HTTP {status}）：{_short(response.text)}"
                )
            elif status >= 400:
                # 4xx 属于不可重试错误，直接抛出
                raise ImageProviderError(
                    f"qwen-image 调用被拒绝（HTTP {status}）：{_short(response.text)}"
                )
            else:
                try:
                    data = response.json()
                except ValueError as exc:
                    raise ImageProviderError(
                        f"qwen-image 响应不是合法 JSON：{_short(response.text)}"
                    ) from exc
                image_url = _extract_image_url(data)
                if not image_url:
                    raise ImageProviderError(
                        f"qwen-image 响应中没有图片地址：{_short(str(data))}"
                    )
                return {
                    "image_url": image_url,
                    "request_id": str(data.get("request_id") or ""),
                }

        logger.warning(
            "qwen-image attempt=%d/%d error=%s",
            attempt,
            attempts,
            type(last_error).__name__ if last_error else "unknown",
        )
        if attempt >= attempts:
            break
        time.sleep(min(0.5 * (2 ** (attempt - 1)), 3.0))

    raise last_error or ImageProviderError("qwen-image 调用失败")
