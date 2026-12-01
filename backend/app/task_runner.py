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

from app import asset_prompt, config_store, qwen_image_client, wanx_client
from app.core.config import settings
from app.db import SessionLocal
from app.models import Asset, AssetTask

logger = logging.getLogger("app.task_runner")

STEP_DELAY_SECONDS = 0.6
POLL_INTERVAL_SECONDS = 2.0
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
        task.error = f"任务超时：执行超过 {timeout_seconds} 秒未完成"
    if stuck:
        db.commit()
    return len(stuck)


def _run_task(task_id: int) -> None:
    """按 ASSET_MODE 分发：real 仅处理 image；video_script 始终走 Mock 执行器。"""
    db = SessionLocal()
    try:
        task = db.get(AssetTask, task_id)
        if task is None or task.status != "pending":
            return

        if settings.asset_mode == "real" and task.type == "image":
            _run_real_image_task(db, task)
        else:
            _run_mock_task(db, task)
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


def _run_mock_task(db: Session, task: AssetTask) -> None:
    """一期 Mock 执行器（ASSET_MODE=mock 全类型 / real 模式的 video_script）。"""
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


def _run_real_image_task(db: Session, task: AssetTask) -> None:
    """通义万相真实生图：提交 -> 轮询映射六态 -> 下载到本地 -> 落 Asset。

    取消：本地置 cancelled 后本循环在下一轮退出，服务商侧任务不主动取消（可接受）。
    重启恢复：running 会被标记 failed（可重试）；若进程在服务商 PENDING 阶段中断，
    本地 pending 且带 provider_task_id 的任务重新入队后会继续轮询，不会重复提交。
    """
    timeout_seconds = config_store.get_queue_params(db)["timeout_seconds"]
    started = time.monotonic()

    try:
        # 按配置 model 前缀分发：qwen-image 走同步分支，wanx 走原异步逻辑
        model = str(wanx_client.load_image_config().get("model") or "")
        if model.startswith("qwen-image"):
            _run_qwen_image_task(db, task, timeout_seconds, started)
            return
        if not model.startswith("wanx"):
            task.status = "failed"
            task.error = f"不支持的生图模型：{model}"
            db.commit()
            return

        if not task.provider_task_id:
            prompt = asset_prompt.build_image_prompt(db, task)
            task.status = "running"
            task.progress = 10
            task.error = None
            db.commit()
            task.provider_task_id = wanx_client.submit_image_task(prompt)
            task.progress = 20
            db.commit()
            logger.info("生图任务 %s 已提交，provider_task_id=%s", task.id, task.provider_task_id)

        while True:
            if _stop_event.is_set():
                return
            db.refresh(task)
            if task.status in {"cancelled", "timeout", "failed"}:
                return
            if time.monotonic() - started > timeout_seconds:
                task.status = "timeout"
                task.error = f"生图超时：执行超过 {timeout_seconds} 秒未完成"
                db.commit()
                return

            info = wanx_client.fetch_image_task(task.provider_task_id)
            provider_status = info["status"]

            if provider_status in {"PENDING", "QUEUED"}:
                task.status = "pending"
                task.progress = 10
                db.commit()
            elif provider_status == "RUNNING":
                task.status = "running"
                task.progress = min(90, max(task.progress, 30) + 10)
                db.commit()
            elif provider_status == "SUCCEEDED":
                urls = info["urls"]
                if not urls:
                    task.status = "failed"
                    task.error = "生图成功但未返回图片地址"
                    db.commit()
                    return
                path = wanx_client.download_image(urls[0], settings.assets_files_dir, task.id)
                url = f"/api/assets-files/{path.name}"
                task.status = "succeeded"
                task.progress = 100
                task.result_url = url
                db.add(
                    Asset(
                        product_id=task.product_id,
                        task_id=task.id,
                        url=url,
                        tags=[],
                        review_status="pending",
                        is_archived=False,
                    )
                )
                db.commit()
                logger.info("生图任务 %s 成功，文件=%s", task.id, path.name)
                return
            elif provider_status == "FAILED":
                task.status = "failed"
                task.error = f"生图失败：{info['error'] or '服务商返回失败'}"
                db.commit()
                return
            elif provider_status == "CANCELED":
                task.status = "cancelled"
                task.error = "服务商已取消"
                db.commit()
                return
            else:
                # UNKNOWN 等：维持 running，下一轮继续查询
                task.status = "running"
                db.commit()

            time.sleep(POLL_INTERVAL_SECONDS)
    except wanx_client.ImageProviderError as exc:
        logger.warning("生图任务 %s 失败：%s", task.id, exc)
        task.status = "failed"
        task.error = str(exc)
        db.commit()


def _run_qwen_image_task(
    db: Session, task: AssetTask, timeout_seconds: int, started: float
) -> None:
    """qwen-image 同步分支：一次请求直接拿图片地址。

    同步接口没有服务商任务 id，provider_task_id 存 request_id 便于排查；
    下载落盘、Asset 落库、超时与取消判定沿用万相分支的机制。
    """
    prompt = asset_prompt.build_image_prompt(db, task)
    task.status = "running"
    task.progress = 30
    task.error = None
    db.commit()

    result = qwen_image_client.generate_image(prompt)

    db.refresh(task)
    if task.status in {"cancelled", "timeout", "failed"}:
        return

    task.provider_task_id = result.get("request_id") or None
    task.progress = 85
    db.commit()

    if time.monotonic() - started > timeout_seconds:
        task.status = "timeout"
        task.error = f"生图超时：执行超过 {timeout_seconds} 秒未完成"
        db.commit()
        return

    path = wanx_client.download_image(result["image_url"], settings.assets_files_dir, task.id)
    url = f"/api/assets-files/{path.name}"
    task.status = "succeeded"
    task.progress = 100
    task.result_url = url
    db.add(
        Asset(
            product_id=task.product_id,
            task_id=task.id,
            url=url,
            tags=[],
            review_status="pending",
            is_archived=False,
        )
    )
    db.commit()
    logger.info("qwen-image 任务 %s 成功，文件=%s", task.id, path.name)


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
