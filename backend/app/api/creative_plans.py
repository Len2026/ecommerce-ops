"""创意方案：主图方案 / 短视频脚本的 Mock 生成与在线编辑。

生成依据固定为「该商品最新一条诊断」，无诊断时拒绝生成并提示先生成诊断。
所有查询强制按 product_id 隔离。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import ai as ai_service
from app.api.serializers import creative_plan_out
from app.db import get_db
from app.models import CreativePlan, Diagnosis, Product
from app.schemas import (
    CreativePlanGenerate,
    CreativePlanOut,
    CreativePlanUpdate,
    ImagePlanContent,
    VideoScriptContent,
)

router = APIRouter(tags=["creative-plans"])

VALID_TYPES = {"image", "video_script"}


def _load_product(db: Session, product_id: int) -> Product:
    product = db.execute(
        select(Product).options(selectinload(Product.skus)).where(Product.id == product_id)
    ).scalars().first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _latest_diagnosis(db: Session, product_id: int) -> Diagnosis | None:
    return db.execute(
        select(Diagnosis)
        .where(Diagnosis.product_id == product_id)
        .order_by(Diagnosis.id.desc())
    ).scalars().first()


def _get_plan(db: Session, plan_id: int) -> CreativePlan:
    plan = db.get(CreativePlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="创意方案不存在")
    return plan


@router.post(
    "/products/{product_id}/creative-plans/generate",
    response_model=list[CreativePlanOut],
    status_code=status.HTTP_201_CREATED,
    summary="生成创意方案（Mock，≥3 组）",
)
def generate_plans(
    product_id: int, payload: CreativePlanGenerate, db: Session = Depends(get_db)
) -> list[CreativePlanOut]:
    product = _load_product(db, product_id)
    diagnosis = _latest_diagnosis(db, product.id)
    if diagnosis is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该商品还没有诊断，请先在 A 区「生成诊断」后再生成创意方案",
        )

    if payload.type == "image":
        items = ai_service.generate_image_plans(product, diagnosis)
    else:
        items = ai_service.generate_video_scripts(product, diagnosis)

    plans = [
        CreativePlan(
            product_id=product.id,
            diagnosis_id=diagnosis.id,
            type=payload.type,
            title=item["title"],
            content=item["content"],
            status="draft",
        )
        for item in items
    ]
    db.add_all(plans)
    db.commit()
    for plan in plans:
        db.refresh(plan)
    return [creative_plan_out(plan) for plan in plans]


@router.get(
    "/products/{product_id}/creative-plans",
    response_model=list[CreativePlanOut],
    summary="创意方案列表（最新在前）",
)
def list_plans(
    product_id: int,
    type: str | None = Query(default=None, description="image / video_script"),
    db: Session = Depends(get_db),
) -> list[CreativePlanOut]:
    _load_product(db, product_id)
    if type is not None and type not in VALID_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="type 只能是 image 或 video_script"
        )
    stmt = select(CreativePlan).where(CreativePlan.product_id == product_id)
    if type is not None:
        stmt = stmt.where(CreativePlan.type == type)
    rows = db.execute(stmt.order_by(CreativePlan.id.desc())).scalars().all()
    return [creative_plan_out(plan) for plan in rows]


@router.put("/creative-plans/{plan_id}", response_model=CreativePlanOut, summary="在线编辑保存")
def update_plan(
    plan_id: int, payload: CreativePlanUpdate, db: Session = Depends(get_db)
) -> CreativePlanOut:
    plan = _get_plan(db, plan_id)

    if payload.title is not None:
        title = payload.title.strip()
        if not title:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="标题不能为空")
        plan.title = title

    if payload.content is not None:
        try:
            if plan.type == "image":
                validated = ImagePlanContent.model_validate(payload.content)
            else:
                validated = VideoScriptContent.model_validate(payload.content)
        except ValidationError as exc:
            first = exc.errors()[0]
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"内容结构不符合 {plan.type} 规范：{first.get('msg', '校验失败')}",
            ) from exc
        plan.content = validated.model_dump()

    db.commit()
    db.refresh(plan)
    return creative_plan_out(plan)


@router.post("/creative-plans/{plan_id}/confirm", response_model=CreativePlanOut, summary="确认方案")
def confirm_plan(plan_id: int, db: Session = Depends(get_db)) -> CreativePlanOut:
    plan = _get_plan(db, plan_id)
    plan.status = "confirmed"
    db.commit()
    db.refresh(plan)
    return creative_plan_out(plan)


@router.post("/creative-plans/{plan_id}/archive", response_model=CreativePlanOut, summary="归档方案")
def archive_plan(plan_id: int, db: Session = Depends(get_db)) -> CreativePlanOut:
    plan = _get_plan(db, plan_id)
    plan.status = "archived"
    db.commit()
    db.refresh(plan)
    return creative_plan_out(plan)
