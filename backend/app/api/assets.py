"""素材任务与素材库接口。

- 任务：创建 / 按商品列表 / 详情 / 取消 / 重试
- 素材：按商品列表 / 审核（pending/approved/rejected）/ 打标 / 归档（is_archived 独立字段）
- 占位图：本地生成 SVG，不依赖任何外部生图服务
"""

from __future__ import annotations

from html import escape

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config_store, task_runner
from app.api.serializers import asset_out, asset_task_out
from app.db import get_db
from app.models import Asset, AssetTask, CreativePlan, Product
from app.schemas import AssetOut, AssetTaskCreate, AssetTaskOut, AssetUpdate

router = APIRouter(tags=["assets"])

TASK_TERMINAL = {"succeeded", "failed", "timeout", "cancelled"}


def _load_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _get_task(db: Session, task_id: int) -> AssetTask:
    task = db.get(AssetTask, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="素材任务不存在")
    return task


def _get_asset(db: Session, asset_id: int) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="素材不存在")
    return asset


@router.post(
    "/products/{product_id}/asset-tasks",
    response_model=AssetTaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="创建素材生成任务",
)
def create_task(
    product_id: int, payload: AssetTaskCreate, db: Session = Depends(get_db)
) -> AssetTaskOut:
    product = _load_product(db, product_id)

    if payload.plan_id is not None:
        plan = db.get(CreativePlan, payload.plan_id)
        if plan is None or plan.product_id != product.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="关联的创意方案不存在或不属于该商品",
            )
        if plan.type != payload.type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="创意方案类型与任务类型不一致",
            )

    task = AssetTask(
        product_id=product.id,
        plan_id=payload.plan_id,
        type=payload.type,
        status="pending",
        progress=0,
        force_fail=payload.force_fail,
        force_timeout=payload.force_timeout,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    task_runner.enqueue(task.id)
    return asset_task_out(task)


@router.get(
    "/products/{product_id}/asset-tasks",
    response_model=list[AssetTaskOut],
    summary="商品素材任务列表（最新在前）",
)
def list_tasks(product_id: int, db: Session = Depends(get_db)) -> list[AssetTaskOut]:
    _load_product(db, product_id)
    task_runner.sweep_timeouts(db)
    rows = db.execute(
        select(AssetTask).where(AssetTask.product_id == product_id).order_by(AssetTask.id.desc())
    ).scalars().all()
    return [asset_task_out(task) for task in rows]


@router.get("/asset-tasks/{task_id}", response_model=AssetTaskOut, summary="任务详情（轮询）")
def get_task(task_id: int, db: Session = Depends(get_db)) -> AssetTaskOut:
    task_runner.sweep_timeouts(db)
    return asset_task_out(_get_task(db, task_id))


@router.post("/asset-tasks/{task_id}/cancel", response_model=AssetTaskOut, summary="取消任务")
def cancel_task(task_id: int, db: Session = Depends(get_db)) -> AssetTaskOut:
    task_runner.sweep_timeouts(db)
    task = _get_task(db, task_id)
    if task.status not in {"pending", "running"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"当前状态（{task.status}）不可取消",
        )
    task.status = "cancelled"
    task.error = "用户取消"
    db.commit()
    db.refresh(task)
    return asset_task_out(task)


@router.post("/asset-tasks/{task_id}/retry", response_model=AssetTaskOut, summary="重试任务")
def retry_task(task_id: int, db: Session = Depends(get_db)) -> AssetTaskOut:
    task_runner.sweep_timeouts(db)
    task = _get_task(db, task_id)
    if task.status not in {"failed", "timeout"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="只有失败或超时的任务可以重试",
        )
    max_retry = config_store.get_queue_params(db)["max_retry"]
    if task.retry_count >= max_retry:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=task_runner.MAX_RETRY_ERROR
        )

    task.status = "pending"
    task.progress = 0
    task.error = None
    task.result_url = None
    task.provider_task_id = None
    task.retry_count += 1
    task.force_fail = False
    task.force_timeout = False
    db.commit()
    db.refresh(task)
    task_runner.enqueue(task.id)
    return asset_task_out(task)


@router.get(
    "/products/{product_id}/assets",
    response_model=list[AssetOut],
    summary="素材库列表",
)
def list_assets(
    product_id: int,
    review_status: str | None = Query(default=None, description="pending / approved / rejected"),
    archived: bool | None = Query(default=None, description="true 只看已归档，false 只看未归档"),
    tag: str | None = Query(default=None, description="按标签过滤"),
    db: Session = Depends(get_db),
) -> list[AssetOut]:
    _load_product(db, product_id)
    if review_status is not None and review_status not in {"pending", "approved", "rejected"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="review_status 只能是 pending / approved / rejected",
        )

    stmt = select(Asset).where(Asset.product_id == product_id).order_by(Asset.id.desc())
    if review_status is not None:
        stmt = stmt.where(Asset.review_status == review_status)
    if archived is not None:
        stmt = stmt.where(Asset.is_archived == archived)

    assets = db.execute(stmt).scalars().all()
    if tag:
        assets = [asset for asset in assets if tag in (asset.tags or [])]
    return [asset_out(asset) for asset in assets]


@router.patch("/assets/{asset_id}", response_model=AssetOut, summary="审核 / 打标 / 归档")
def update_asset(
    asset_id: int, payload: AssetUpdate, db: Session = Depends(get_db)
) -> AssetOut:
    asset = _get_asset(db, asset_id)
    data = payload.model_dump(exclude_unset=True)

    if "tags" in data and data["tags"] is not None:
        cleaned: list[str] = []
        for tag in data["tags"]:
            value = str(tag).strip()
            if value and value not in cleaned:
                cleaned.append(value)
        asset.tags = cleaned
    if data.get("review_status") is not None:
        asset.review_status = data["review_status"]
    if data.get("is_archived") is not None:
        asset.is_archived = data["is_archived"]

    db.commit()
    db.refresh(asset)
    return asset_out(asset)


@router.get("/placeholders/{kind}.svg", summary="本地占位素材（Mock）", include_in_schema=False)
def placeholder_svg(kind: str, seed: int = 0, label: str | None = None) -> Response:
    if kind not in {"image", "video_script"}:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="不支持的占位类型")
    title = escape(label or ("示例图片素材" if kind == "image" else "示例视频素材"))
    sub = escape(f"#{seed}" if seed else "")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="1280" '
        'viewBox="0 0 720 1280">'
        "<defs><linearGradient id=\"g\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"1\">"
        '<stop offset="0%" stop-color="#eef3fb"/><stop offset="100%" stop-color="#dbe7f8"/>'
        "</linearGradient></defs>"
        '<rect width="720" height="1280" fill="url(#g)"/>'
        '<rect x="60" y="420" width="600" height="440" rx="24" fill="#ffffff" opacity="0.85"/>'
        '<text x="360" y="600" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" '
        f'font-size="44" fill="#409eff">{title}</text>'
        '<text x="360" y="680" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" '
        f'font-size="30" fill="#909399">{sub}</text>'
        '<text x="360" y="1200" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" '
        'font-size="24" fill="#c0c4cc">MOCK PLACEHOLDER</text>'
        "</svg>"
    )
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "no-store"},
    )
