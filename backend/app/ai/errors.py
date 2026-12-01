"""AI 生成异常（不依赖 openai，供 mock/real 与全局异常处理共用）。"""

from __future__ import annotations


class LLMError(Exception):
    """AI 生成相关错误基类；全局异常处理映射为 502。"""


class LLMNotConfigured(LLMError):
    """未配置 DASHSCOPE_API_KEY 等必要配置。"""


class LLMCallError(LLMError):
    """调用服务商失败（鉴权 / 限流 / 超时 / 5xx）。"""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMOutputInvalid(LLMError):
    """模型返回无法解析为 JSON 或不满足结构契约。"""

    def __init__(self, message: str, *, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []
