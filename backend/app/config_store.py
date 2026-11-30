"""系统配置读写（sys_configs）。不保存任何密钥明文。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import SysConfig

PROVIDER_KEYS = {
    "llm": "provider_llm",
    "image": "provider_image",
    "video": "provider_video",
}
QUEUE_KEY = "queue_params"

PROVIDER_DEFAULTS: dict[str, dict] = {
    "llm": {"name": "占位-LLM", "base_url": "", "model": "", "timeout": 30, "retry": 2},
    "image": {"name": "占位-生图", "base_url": "", "model": "", "timeout": 60, "retry": 2},
    "video": {"name": "占位-生视频", "base_url": "", "model": "", "timeout": 120, "retry": 1},
}

DEFAULT_QUEUE = {
    "concurrency": settings.queue_concurrency,
    "timeout_seconds": settings.task_timeout_seconds,
    "max_retry": settings.task_max_retry,
}


def get_config(db: Session, key: str, default: dict) -> dict:
    row = db.execute(
        select(SysConfig).where(SysConfig.config_key == key)
    ).scalars().first()
    if row is None or not isinstance(row.config_value, dict):
        return dict(default)
    return {**default, **row.config_value}


def save_config(db: Session, key: str, value: dict) -> None:
    row = db.execute(
        select(SysConfig).where(SysConfig.config_key == key)
    ).scalars().first()
    if row is None:
        db.add(SysConfig(config_key=key, config_value=dict(value)))
    else:
        row.config_value = dict(value)
    db.commit()


def get_queue_params(db: Session) -> dict:
    raw = get_config(db, QUEUE_KEY, DEFAULT_QUEUE)
    return {
        "concurrency": int(raw.get("concurrency", DEFAULT_QUEUE["concurrency"])),
        "timeout_seconds": int(raw.get("timeout_seconds", DEFAULT_QUEUE["timeout_seconds"])),
        "max_retry": int(raw.get("max_retry", DEFAULT_QUEUE["max_retry"])),
    }
