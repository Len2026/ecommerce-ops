"""经营数据回填：一条记录 = 一个周期汇总（如「近7天」），不按日拆分。

ctr / cvr 由后端计算（百分比数值），前端只读；roi 为回填项。
"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.serializers import metric_record_out
from app.db import get_db
from app.models import MetricRecord, Product
from app.schemas import MetricRecordCreate, MetricRecordOut, MetricRecordUpdate, OkOut

router = APIRouter(tags=["metrics"])


def _load_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _get_record(db: Session, record_id: int) -> MetricRecord:
    record = db.get(MetricRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="经营数据不存在")
    return record


def _ctr(impressions: int, clicks: int) -> Decimal:
    if impressions <= 0:
        return Decimal("0")
    return (Decimal(clicks) / Decimal(impressions) * 100).quantize(Decimal("0.01"))


def _cvr(clicks: int, conversions: int) -> Decimal:
    if clicks <= 0:
        return Decimal("0")
    return (Decimal(conversions) / Decimal(clicks) * 100).quantize(Decimal("0.01"))


@router.get(
    "/products/{product_id}/metrics",
    response_model=list[MetricRecordOut],
    summary="经营数据列表（最新在前）",
)
def list_metrics(product_id: int, db: Session = Depends(get_db)) -> list[MetricRecordOut]:
    _load_product(db, product_id)
    rows = db.execute(
        select(MetricRecord)
        .where(MetricRecord.product_id == product_id)
        .order_by(MetricRecord.id.desc())
    ).scalars().all()
    return [metric_record_out(record) for record in rows]


@router.post(
    "/products/{product_id}/metrics",
    response_model=MetricRecordOut,
    status_code=status.HTTP_201_CREATED,
    summary="回填经营数据（周期汇总）",
)
def create_metric(
    product_id: int, payload: MetricRecordCreate, db: Session = Depends(get_db)
) -> MetricRecordOut:
    _load_product(db, product_id)
    record = MetricRecord(
        product_id=product_id,
        period_note=payload.period_note.strip(),
        gmv=Decimal(str(payload.gmv)),
        impressions=payload.impressions,
        clicks=payload.clicks,
        conversions=payload.conversions,
        ctr=_ctr(payload.impressions, payload.clicks),
        cvr=_cvr(payload.clicks, payload.conversions),
        roi=Decimal(str(payload.roi)),
        target_gmv=Decimal(str(payload.target_gmv)),
        target_ctr=Decimal(str(payload.target_ctr)),
        target_cvr=Decimal(str(payload.target_cvr)),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return metric_record_out(record)


@router.put("/metrics/{record_id}", response_model=MetricRecordOut, summary="更新经营数据")
def update_metric(
    record_id: int, payload: MetricRecordUpdate, db: Session = Depends(get_db)
) -> MetricRecordOut:
    record = _get_record(db, record_id)
    data = payload.model_dump(exclude_unset=True)

    if isinstance(data.get("period_note"), str):
        data["period_note"] = data["period_note"].strip()
        if not data["period_note"]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="周期说明不能为空"
            )
    for field in ("gmv", "roi", "target_gmv", "target_ctr", "target_cvr"):
        if field in data and data[field] is not None:
            data[field] = Decimal(str(data[field]))

    for field, value in data.items():
        setattr(record, field, value)

    record.ctr = _ctr(record.impressions, record.clicks)
    record.cvr = _cvr(record.clicks, record.conversions)

    db.commit()
    db.refresh(record)
    return metric_record_out(record)


@router.delete("/metrics/{record_id}", response_model=OkOut, summary="删除经营数据")
def delete_metric(record_id: int, db: Session = Depends(get_db)) -> OkOut:
    record = _get_record(db, record_id)
    db.delete(record)
    db.commit()
    return OkOut()
