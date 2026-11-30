"""竞品增删改查，竞品必须绑定商品（一期只做手工录入）。"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Competitor, Product
from app.schemas import CompetitorCreate, CompetitorOut, CompetitorUpdate, OkOut

router = APIRouter(tags=["competitors"])


def _require_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _get_competitor(db: Session, competitor_id: int) -> Competitor:
    competitor = db.get(Competitor, competitor_id)
    if competitor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="竞品不存在")
    return competitor


def _out(competitor: Competitor) -> CompetitorOut:
    return CompetitorOut(
        id=competitor.id,
        product_id=competitor.product_id,
        name=competitor.name,
        price=float(competitor.price),
        selling_points=competitor.selling_points,
        notes=competitor.notes,
    )


@router.get(
    "/products/{product_id}/competitors",
    response_model=list[CompetitorOut],
    summary="竞品列表",
)
def list_competitors(product_id: int, db: Session = Depends(get_db)) -> list[CompetitorOut]:
    _require_product(db, product_id)
    rows = db.execute(
        select(Competitor).where(Competitor.product_id == product_id).order_by(Competitor.id)
    ).scalars().all()
    return [_out(c) for c in rows]


@router.post(
    "/products/{product_id}/competitors",
    response_model=CompetitorOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增竞品",
)
def create_competitor(
    product_id: int, payload: CompetitorCreate, db: Session = Depends(get_db)
) -> CompetitorOut:
    _require_product(db, product_id)
    competitor = Competitor(
        product_id=product_id,
        name=payload.name.strip(),
        price=Decimal(str(payload.price)),
        selling_points=payload.selling_points,
        notes=payload.notes,
    )
    db.add(competitor)
    db.commit()
    db.refresh(competitor)
    return _out(competitor)


@router.put("/competitors/{competitor_id}", response_model=CompetitorOut, summary="更新竞品")
def update_competitor(
    competitor_id: int, payload: CompetitorUpdate, db: Session = Depends(get_db)
) -> CompetitorOut:
    competitor = _get_competitor(db, competitor_id)
    data = payload.model_dump(exclude_unset=True)
    if "price" in data and data["price"] is not None:
        data["price"] = Decimal(str(data["price"]))
    if isinstance(data.get("name"), str):
        data["name"] = data["name"].strip()
    for field, value in data.items():
        setattr(competitor, field, value)
    db.commit()
    db.refresh(competitor)
    return _out(competitor)


@router.delete("/competitors/{competitor_id}", response_model=OkOut, summary="删除竞品")
def delete_competitor(competitor_id: int, db: Session = Depends(get_db)) -> OkOut:
    competitor = _get_competitor(db, competitor_id)
    db.delete(competitor)
    db.commit()
    return OkOut()
