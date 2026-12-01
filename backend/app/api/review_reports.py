"""经营复盘报告：Mock 生成、列表、详情、行动项转入下一轮诊断。

数据严格限定当前商品：最新周期 MetricRecord + 最新诊断 + 已确认创意方案 +
已审核通过且未归档素材 + 已审批投放建议。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import ai as ai_service
from app.api.serializers import diagnosis_out, review_report_out
from app.db import get_db
from app.models import AdPlan, Asset, CreativePlan, Diagnosis, MetricRecord, Product, ReviewReport
from app.schemas import DiagnosisOut, ReviewReportOut

router = APIRouter(tags=["review-reports"])


def _load_product(db: Session, product_id: int) -> Product:
    product = db.execute(
        select(Product)
        .options(selectinload(Product.competitors))
        .where(Product.id == product_id)
    ).scalars().first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _latest_metric(db: Session, product_id: int) -> MetricRecord | None:
    return db.execute(
        select(MetricRecord)
        .where(MetricRecord.product_id == product_id)
        .order_by(MetricRecord.id.desc())
    ).scalars().first()


def _latest_diagnosis(db: Session, product_id: int) -> Diagnosis | None:
    return db.execute(
        select(Diagnosis)
        .where(Diagnosis.product_id == product_id)
        .order_by(Diagnosis.id.desc())
    ).scalars().first()


def _get_report(db: Session, report_id: int) -> ReviewReport:
    report = db.get(ReviewReport, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="复盘报告不存在")
    return report


@router.post(
    "/products/{product_id}/review-reports/generate",
    response_model=ReviewReportOut,
    status_code=status.HTTP_201_CREATED,
    summary="生成复盘报告（Mock，SPEC 6.4 五段）",
)
def generate_report(product_id: int, db: Session = Depends(get_db)) -> ReviewReportOut:
    product = _load_product(db, product_id)

    metric = _latest_metric(db, product.id)
    if metric is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先在 C 区回填经营数据（周期汇总）后再生成复盘报告",
        )

    diagnosis = _latest_diagnosis(db, product.id)
    confirmed_plans = list(
        db.execute(
            select(CreativePlan)
            .where(CreativePlan.product_id == product.id, CreativePlan.status == "confirmed")
            .order_by(CreativePlan.id.desc())
        ).scalars().all()
    )
    approved_assets = list(
        db.execute(
            select(Asset)
            .where(
                Asset.product_id == product.id,
                Asset.review_status == "approved",
                Asset.is_archived.is_(False),
            )
            .order_by(Asset.id.desc())
        ).scalars().all()
    )
    ad_plans = list(
        db.execute(
            select(AdPlan)
            .where(AdPlan.product_id == product.id, AdPlan.decision != "pending")
            .order_by(AdPlan.id.desc())
        ).scalars().all()
    )

    content = ai_service.generate_review_report(
        product=product,
        metric=metric,
        diagnosis=diagnosis,
        confirmed_plans=confirmed_plans,
        approved_assets=approved_assets,
        ad_plans=ad_plans,
    )
    report = ReviewReport(product_id=product.id, content=content)
    db.add(report)
    db.commit()
    db.refresh(report)
    return review_report_out(report)


@router.get(
    "/products/{product_id}/review-reports",
    response_model=list[ReviewReportOut],
    summary="复盘报告列表（最新在前）",
)
def list_reports(product_id: int, db: Session = Depends(get_db)) -> list[ReviewReportOut]:
    _load_product(db, product_id)
    rows = db.execute(
        select(ReviewReport)
        .where(ReviewReport.product_id == product_id)
        .order_by(ReviewReport.id.desc())
    ).scalars().all()
    return [review_report_out(report) for report in rows]


@router.get(
    "/review-reports/{report_id}", response_model=ReviewReportOut, summary="复盘报告详情"
)
def get_report(report_id: int, db: Session = Depends(get_db)) -> ReviewReportOut:
    return review_report_out(_get_report(db, report_id))


@router.post(
    "/review-reports/{report_id}/to-diagnosis",
    response_model=DiagnosisOut,
    status_code=status.HTTP_201_CREATED,
    summary="行动项转入下一轮诊断（新建草稿）",
)
def to_diagnosis(report_id: int, db: Session = Depends(get_db)) -> DiagnosisOut:
    report = _get_report(db, report_id)
    performance = (report.content or {}).get("performance_review") or {}
    action_items = [str(item).strip() for item in performance.get("action_items") or [] if str(item).strip()]
    if not action_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该复盘报告没有可转入的行动项"
        )

    diagnosis = Diagnosis(
        product_id=report.product_id,
        audience="",
        price_band_analysis="",
        selling_point_matrix=[],
        conversion_blockers=[],
        optimization_directions=action_items,
        source_action_items=action_items,
        status="draft",
    )
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)
    return diagnosis_out(diagnosis)
