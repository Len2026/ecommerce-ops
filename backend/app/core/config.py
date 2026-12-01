"""全局配置：只从环境变量读取，禁止在代码里硬编码任何密钥。"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_DIR / "data"

load_dotenv(BACKEND_DIR / ".env")


def _default_database_url() -> str:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{(DATA_DIR / 'ecommerce.db').as_posix()}"


class Settings:
    app_name: str = "电商运营助手 API"
    app_version: str = "0.1.0"
    api_prefix: str = "/api"
    app_env: str = os.getenv("APP_ENV", "development")

    # 表结构按可迁移到 PostgreSQL 的方式设计，切换只改 DATABASE_URL
    database_url: str = os.getenv("DATABASE_URL") or _default_database_url()

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # 任务队列参数（M4 起使用；P4 配置页保存后以 sys_configs 为准）
    queue_concurrency: int = int(os.getenv("QUEUE_CONCURRENCY", "2"))
    task_timeout_seconds: int = int(os.getenv("TASK_TIMEOUT_SECONDS", "60"))
    task_max_retry: int = int(os.getenv("TASK_MAX_RETRY", "3"))

    # 文本生成模式：mock（默认）/ real；非法值启动即报错，不静默降级
    ai_mode: str = os.getenv("AI_MODE", "mock").strip().lower()

    # 素材执行器模式：mock（默认）/ real；real 时仅 image 走万相，video_script 仍走 Mock
    asset_mode: str = os.getenv("ASSET_MODE", "mock").strip().lower()

    # 真实生图落盘目录（Git 忽略；通过静态路由对外提供访问）
    assets_files_dir: Path = DATA_DIR / "assets_files"

    # 登录鉴权：密钥只读环境变量；未配置时用开发默认值并在启动日志告警
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-insecure-secret-change-me-32bytes-min")
    jwt_expire_hours: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))


settings = Settings()

if settings.ai_mode not in {"mock", "real"}:
    raise RuntimeError(
        f"AI_MODE 只能为 mock 或 real，当前值：{settings.ai_mode!r}（请检查 backend/.env）"
    )

if settings.asset_mode not in {"mock", "real"}:
    raise RuntimeError(
        f"ASSET_MODE 只能为 mock 或 real，当前值：{settings.asset_mode!r}（请检查 backend/.env）"
    )
