"""投放建议与人工审批。

红线（SPEC 第 9 节）：
- 只生成建议文本 + 记录人工审批，不调用任何外部广告平台接口；
- 不存在自动创建广告计划、自动扣费的代码路径；
- 素材组合只允许引用该商品 review_status=approved 的素材。
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import ai as ai_service
from app.api.serializers import ad_plan_out
from app.db import get_db
from app.models import AdPlan, Asset, Diagnosis, Product
from app.schemas import AdPlanDecision, AdPlanOut

router = APIRouter(tags=["ad-plans"])


def _load_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _latest_diagnosis(db: Session, product_id: int) -> Diagnosis | None:
    return db.execute(
        select(Diagnosis)
        .where(Diagnosis.product_id == product_id)
        .order_by(Diagnosis.id.desc())
    ).scalars().first()


def _approved_assets(db: Session, product_id: int) -> list[Asset]:
    return list(
        db.execute(
            select(Asset)
            .options(joinedload(Asset.task))
            .where(
                Asset.product_id == product_id,
                Asset.review_status == "approved",
                Asset.is_archived.is_(False),
            )
            .order_by(Asset.id.desc())
        ).unique().scalars().all()
    )


def _get_plan(db: Session, plan_id: int) -> AdPlan:
    plan = db.get(AdPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="投放建议不存在")
    return plan


@router.post(
    "/products/{product_id}/ad-plans/generate",
    response_model=AdPlanOut,
    status_code=status.HTTP_201_CREATED,
    summary="生成投放建议（Mock）",
)
def generate_ad_plan(product_id: int, db: Session = Depends(get_db)) -> AdPlanOut:
    product = _load_product(db, product_id)
    diagnosis = _latest_diagnosis(db, product.id)
    approved = _approved_assets(db, product.id)
    content = ai_service.generate_ad_plan(product, diagnosis, approved)

    plan = AdPlan(product_id=product.id, decision="pending", **content)
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return ad_plan_out(plan)


@router.get(
    "/products/{product_id}/ad-plans",
    response_model=list[AdPlanOut],
    summary="投放建议与审批记录列表（最新在前）",
)
def list_ad_plans(product_id: int, db: Session = Depends(get_db)) -> list[AdPlanOut]:
    _load_product(db, product_id)
    rows = db.execute(
        select(AdPlan).where(AdPlan.product_id == product_id).order_by(AdPlan.id.desc())
    ).scalars().all()
    return [ad_plan_out(plan) for plan in rows]


@router.post("/ad-plans/{plan_id}/decision", response_model=AdPlanOut, summary="确认采纳 / 驳回")
def decide_ad_plan(
    plan_id: int, payload: AdPlanDecision, db: Session = Depends(get_db)
) -> AdPlanOut:
    plan = _get_plan(db, plan_id)
    if plan.decision != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该投放建议已完成审批，不可重复操作",
        )

    reviewer = payload.reviewer.strip()
    if not reviewer:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="审批人不能为空"
        )

    remark = (payload.remark or "").strip()
    if payload.decision == "rejected" and not remark:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="驳回时必须填写备注"
        )

    plan.decision = payload.decision
    plan.reviewer = reviewer
    plan.reviewed_at = datetime.utcnow()
    plan.remark = remark or None
    db.commit()
    db.refresh(plan)
    return ad_plan_out(plan)
