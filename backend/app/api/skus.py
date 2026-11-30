"""SKU 增删改查。SKU 永远从属某个商品，禁止跨商品串数据。"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.serializers import sku_out
from app.db import get_db
from app.models import Product, SKU
from app.schemas import OkOut, SKUCreate, SKUOut, SKUUpdate

router = APIRouter(tags=["skus"])


def _require_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _get_sku(db: Session, sku_id: int) -> SKU:
    sku = db.get(SKU, sku_id)
    if sku is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SKU 不存在")
    return sku


@router.get("/products/{product_id}/skus", response_model=list[SKUOut], summary="SKU 列表")
def list_skus(product_id: int, db: Session = Depends(get_db)) -> list[SKUOut]:
    _require_product(db, product_id)
    skus = db.execute(
        select(SKU).where(SKU.product_id == product_id).order_by(SKU.id)
    ).scalars().all()
    return [sku_out(s) for s in skus]


@router.post(
    "/products/{product_id}/skus",
    response_model=SKUOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增 SKU",
)
def create_sku(product_id: int, payload: SKUCreate, db: Session = Depends(get_db)) -> SKUOut:
    _require_product(db, product_id)
    sku = SKU(
        product_id=product_id,
        spec_name=payload.spec_name.strip(),
        stock=payload.stock,
        stock_threshold=payload.stock_threshold,
        price=Decimal(str(payload.price)),
    )
    db.add(sku)
    db.commit()
    db.refresh(sku)
    return sku_out(sku)


@router.put("/skus/{sku_id}", response_model=SKUOut, summary="更新 SKU")
def update_sku(sku_id: int, payload: SKUUpdate, db: Session = Depends(get_db)) -> SKUOut:
    sku = _get_sku(db, sku_id)
    data = payload.model_dump(exclude_unset=True)
    if "price" in data and data["price"] is not None:
        data["price"] = Decimal(str(data["price"]))
    if isinstance(data.get("spec_name"), str):
        data["spec_name"] = data["spec_name"].strip()
    for field, value in data.items():
        setattr(sku, field, value)
    db.commit()
    db.refresh(sku)
    return sku_out(sku)


@router.delete("/skus/{sku_id}", response_model=OkOut, summary="删除 SKU")
def delete_sku(sku_id: int, db: Session = Depends(get_db)) -> OkOut:
    sku = _get_sku(db, sku_id)
    db.delete(sku)
    db.commit()
    return OkOut()
