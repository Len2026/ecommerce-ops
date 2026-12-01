"""DashScope（OpenAI 兼容协议）调用封装。

职责：
- 从 sys_configs 读 base_url / model / timeout / retry，从环境变量读 DASHSCOPE_API_KEY；
- 调用 chat completions，解析 JSON 并交给调用方提供的校验器；
- 传输错误与结构错误分别重试，重试耗尽抛 LLMError 子类（由全局 handler 映射 502）。

本模块会在 import 时加载 openai，因此只允许 real 路径延迟导入。
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any, Callable, TypeVar

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import ValidationError

from app import config_store
from app.ai.errors import LLMCallError, LLMNotConfigured, LLMOutputInvalid
from app.db import SessionLocal

logger = logging.getLogger("app.ai.llm_client")

T = TypeVar("T")

DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "qwen-plus"
DEFAULT_TIMEOUT_SECONDS = 30
MAX_RETRY = 10
MAX_RAW_IN_MESSAGES = 8000
MAX_ERROR_CHARS = 500


def _short(text: str, limit: int = MAX_ERROR_CHARS) -> str:
    compact = " ".join(str(text).split())
    return compact[:limit]


def load_llm_config() -> dict:
    """读取真实调用所需配置；key 只来自环境变量。"""
    with SessionLocal() as db:
        raw = config_store.get_config(
            db,
            config_store.PROVIDER_KEYS["llm"],
            config_store.PROVIDER_DEFAULTS["llm"],
        )

    api_key = (os.getenv("DASHSCOPE_API_KEY") or "").strip()
    if not api_key:
        raise LLMNotConfigured("未配置 DASHSCOPE_API_KEY，无法调用真实文本模型")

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
        "base_url": base_url,
        "model": model,
        "timeout": timeout,
        "retry": max(0, min(retry, MAX_RETRY)),
    }


def _build_client(config: dict) -> OpenAI:
    return OpenAI(
        base_url=config["base_url"],
        api_key=config["api_key"],
        timeout=config["timeout"],
        max_retries=0,
    )


def _call_model(client: OpenAI, model: str, messages: list[dict]) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.3,
    )
    if not response.choices:
        raise ValueError("模型返回空 choices")
    content = response.choices[0].message.content
    if not content or not str(content).strip():
        raise ValueError("模型返回空内容")
    return str(content)


def _balanced_slice(text: str, start: int) -> str:
    """从 start 处的 { 或 [ 开始，按括号配平截取完整 JSON 片段（忽略字符串内的括号）。"""
    open_char = text[start]
    close_char = "}" if open_char == "{" else "]"
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise json.JSONDecodeError("JSON 括号未闭合", text, start)


def extract_json(text: str) -> Any:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    candidates = [pos for pos in (cleaned.find("{"), cleaned.find("[")) if pos >= 0]
    if not candidates:
        raise json.JSONDecodeError("响应中未找到 JSON", cleaned, 0)
    snippet = _balanced_slice(cleaned, min(candidates))
    return json.loads(snippet)


def _validation_message(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        parts = []
        for item in exc.errors()[:5]:
            location = ".".join(str(part) for part in item.get("loc", ()))
            parts.append(f"{location}: {item.get('msg', '')}".strip(": "))
        return _short("；".join(parts) or str(exc))
    return _short(str(exc))


def chat_json(
    scene: str,
    messages: list[dict],
    validator: Callable[[Any], T],
    *,
    retry: int | None = None,
    timeout: int | None = None,
) -> T:
    """调用模型并返回已通过校验的对象；失败按配置重试，耗尽抛 LLMError 子类。"""
    config = load_llm_config()
    max_retry = config["retry"] if retry is None else max(0, min(retry, MAX_RETRY))
    attempts = 1 + max_retry
    client = _build_client({**config, "timeout": timeout or config["timeout"]})
    working_messages = list(messages)

    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            raw = _call_model(client, config["model"], working_messages)
        except AuthenticationError as exc:
            logger.warning(
                "scene=%s attempt=%d/%d error=auth elapsed=%.2fs",
                scene, attempt, attempts, time.monotonic() - started,
            )
            raise LLMCallError(
                "鉴权失败，请检查 DASHSCOPE_API_KEY 是否有效", status_code=401
            ) from exc
        except PermissionDeniedError as exc:
            logger.warning(
                "scene=%s attempt=%d/%d error=permission elapsed=%.2fs",
                scene, attempt, attempts, time.monotonic() - started,
            )
            raise LLMCallError(
                "无权访问该模型，请在百炼控制台确认已开通", status_code=403
            ) from exc
        except (BadRequestError, NotFoundError) as exc:
            status_code = getattr(exc, "status_code", 400)
            logger.warning(
                "scene=%s attempt=%d/%d error=bad_request status=%s elapsed=%.2fs",
                scene, attempt, attempts, status_code, time.monotonic() - started,
            )
            raise LLMCallError(
                f"请求参数或模型配置错误（{status_code}）：{_short(str(exc))}",
                status_code=status_code,
            ) from exc
        except (RateLimitError, APITimeoutError, APIConnectionError, APIStatusError) as exc:
            retryable = isinstance(exc, (RateLimitError, APITimeoutError, APIConnectionError))
            status_code = getattr(exc, "status_code", None)
            if isinstance(exc, APIStatusError) and not retryable and (status_code or 0) < 500:
                logger.warning(
                    "scene=%s attempt=%d/%d error=http_%s elapsed=%.2fs",
                    scene, attempt, attempts, status_code, time.monotonic() - started,
                )
                raise LLMCallError(
                    f"服务商返回错误（{status_code}）：{_short(str(exc))}",
                    status_code=status_code,
                ) from exc

            if attempt >= attempts:
                logger.warning(
                    "scene=%s attempt=%d/%d error=transient_exhausted elapsed=%.2fs",
                    scene, attempt, attempts, time.monotonic() - started,
                )
                raise LLMCallError(
                    f"调用文本模型失败（已尝试 {attempts} 次）：{_short(str(exc))}"
                ) from exc

            logger.warning(
                "scene=%s attempt=%d/%d error=transient_retry elapsed=%.2fs",
                scene, attempt, attempts, time.monotonic() - started,
            )
            time.sleep(min(0.5 * (2 ** (attempt - 1)), 4.0))
            continue
        except ValueError as exc:
            # 空响应等本地可判定异常：按结构失败处理，重试后仍失败则 502
            message = _validation_message(exc)
            logger.warning(
                "scene=%s attempt=%d/%d error=empty_or_invalid elapsed=%.2fs detail=%s",
                scene, attempt, attempts, time.monotonic() - started, message,
            )
            if attempt >= attempts:
                raise LLMOutputInvalid(
                    f"模型输出不符合结构要求（已尝试 {attempts} 次）：{message}"
                ) from exc
            working_messages.append(
                {
                    "role": "user",
                    "content": "上次响应为空或不完整，请重新输出完整 JSON，不要解释。",
                }
            )
            continue

        try:
            payload = extract_json(raw)
            return validator(payload)
        except (json.JSONDecodeError, ValueError) as exc:
            message = _validation_message(exc)
            logger.warning(
                "scene=%s attempt=%d/%d error=invalid_output elapsed=%.2fs detail=%s",
                scene, attempt, attempts, time.monotonic() - started, message,
            )
            if attempt >= attempts:
                raise LLMOutputInvalid(
                    f"模型输出不符合结构要求（已尝试 {attempts} 次）：{message}"
                ) from exc

            working_messages.append(
                {"role": "assistant", "content": raw[:MAX_RAW_IN_MESSAGES]}
            )
            working_messages.append(
                {
                    "role": "user",
                    "content": (
                        f"上次输出不符合要求：{message}。"
                        "请只返回修正后的 JSON，不要解释，不要 Markdown 围栏。"
                    ),
                }
            )

    raise LLMOutputInvalid("模型输出不符合结构要求")
