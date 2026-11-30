"""异步素材任务执行器：进程内队列 + 数据库任务表 + 前端轮询。

严格按 SPEC 第 8 节状态机：
pending -> running -> succeeded | failed | timeout | cancelled
failed / timeout 可重试（retry_count + 1 回到 pending）；pending / running 可人工取消。

MOCK：不接任何真实生图/生视频接口，进度由线程 sleep 模拟，
产出占位素材（/api/placeholders/...）。二期只替换本模块内部实现。
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config_store
from app.core.config import settings
from app.db import SessionLocal
from app.models import Asset, AssetTask

logger = logging.getLogger("app.task_runner")

STEP_DELAY_SECONDS = 0.6
MAX_RETRY_ERROR = "已达到最大重试次数"

_task_queue: "queue.Queue[int]" = queue.Queue()
_threads: list[threading.Thread] = []
_stop_event = threading.Event()
_started = False


def enqueue(task_id: int) -> None:
    _task_queue.put(task_id)


def _utcnow() -> datetime:
    """数据库时间戳为 UTC naive（SQLite CURRENT_TIMESTAMP），保持一致。"""
    return datetime.utcnow()


def sweep_timeouts(db: Session) -> int:
    """把 running 超过配置超时秒数的任务标记为 timeout（惰性检测 + 后台定时双保险）。

    超时秒数优先取配置页保存的 queue_params.timeout_seconds，未配置时用环境变量默认值。
    """
    timeout_seconds = config_store.get_queue_params(db)["timeout_seconds"]
    deadline = _utcnow() - timedelta(seconds=timeout_seconds)
    stuck = db.execute(
        select(AssetTask).where(AssetTask.status == "running", AssetTask.updated_at < deadline)
    ).scalars().all()
    for task in stuck:
        task.status = "timeout"
        task.error = f"MOCK 超时：执行超过 {timeout_seconds} 秒未完成"
    if stuck:
        db.commit()
    return len(stuck)


def _run_task(task_id: int) -> None:
    db = SessionLocal()
    try:
        task = db.get(AssetTask, task_id)
        if task is None or task.status != "pending":
            return

        task.status = "running"
        task.progress = 10
        task.error = None
        db.commit()

        for progress in (35, 60, 85):
            time.sleep(STEP_DELAY_SECONDS)
            db.refresh(task)
            if task.status == "cancelled":
                return
            if task.force_fail:
                task.status = "failed"
                task.progress = progress
                task.error = "MOCK 失败：模拟生图/生视频服务返回 500"
                db.commit()
                return
            if task.force_timeout:
                # 故意不完成，由超时检测标记 timeout
                task.progress = 50
                db.commit()
                return
            task.progress = progress
            db.commit()

        db.refresh(task)
        if task.status == "cancelled":
            return

        placeholder = f"/api/placeholders/{task.type}.svg?seed={task.id}"
        task.status = "succeeded"
        task.progress = 100
        task.result_url = placeholder
        db.add(
            Asset(
                product_id=task.product_id,
                task_id=task.id,
                url=placeholder,
                tags=[],
                review_status="pending",
                is_archived=False,
            )
        )
        db.commit()
    except Exception:  # noqa: BLE001 - 后台线程必须兜底，避免任务卡死
        logger.exception("素材任务 %s 执行异常", task_id)
        db.rollback()
        try:
            failed = db.get(AssetTask, task_id)
            if failed is not None and failed.status not in {"succeeded", "cancelled"}:
                failed.status = "failed"
                failed.error = "系统异常：任务执行失败"
                db.commit()
        except Exception:  # noqa: BLE001
            logger.exception("素材任务 %s 失败状态写入失败", task_id)
    finally:
        db.close()


def _worker_loop() -> None:
    while not _stop_event.is_set():
        try:
            task_id = _task_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            _run_task(task_id)
        finally:
            _task_queue.task_done()


def _sweeper_loop() -> None:
    while not _stop_event.wait(1.0):
        db = SessionLocal()
        try:
            sweep_timeouts(db)
        except Exception:  # noqa: BLE001
            logger.exception("超时检测异常")
            db.rollback()
        finally:
            db.close()


def start_runner() -> None:
    global _started
    if _started:
        return
    _started = True
    _stop_event.clear()
    for index in range(max(1, settings.queue_concurrency)):
        worker = threading.Thread(
            target=_worker_loop, name=f"asset-worker-{index}", daemon=True
        )
        worker.start()
        _threads.append(worker)
    sweeper = threading.Thread(target=_sweeper_loop, name="asset-timeout-sweeper", daemon=True)
    sweeper.start()
    _threads.append(sweeper)


def stop_runner() -> None:
    global _started
    _stop_event.set()
    _started = False


def recover_tasks(db: Session) -> list[int]:
    """服务重启收尾：中断的 running 标记 failed（可重试），pending 重新入队。"""
    interrupted = db.execute(
        select(AssetTask).where(AssetTask.status == "running")
    ).scalars().all()
    for task in interrupted:
        task.status = "failed"
        task.error = "服务重启导致任务中断，可重试"
    db.commit()
    return list(
        db.execute(select(AssetTask.id).where(AssetTask.status == "pending")).scalars().all()
    )
