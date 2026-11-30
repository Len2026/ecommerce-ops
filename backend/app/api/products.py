"""M0 只读商品列表接口：让前端大盘能拿到 seed 示例商品。

注意：仅列表查询，不提供增删改（属于 M1 范围）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import Product
from app.schemas import ProductOut

router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductOut], summary="商品列表（只读）")
def list_products(
    shop_id: int | None = Query(default=None, description="按店铺过滤"),
    keyword: str | None = Query(default=None, description="按商品名模糊搜索"),
    status: str | None = Query(default=None, description="on_sale / paused"),
    db: Session = Depends(get_db),
) -> list[ProductOut]:
    stmt = select(Product).options(joinedload(Product.shop)).order_by(Product.id)
    if shop_id is not None:
        stmt = stmt.where(Product.shop_id == shop_id)
    if keyword:
        stmt = stmt.where(Product.name.contains(keyword))
    if status:
        stmt = stmt.where(Product.status == status)

    products = db.execute(stmt).unique().scalars().all()
    return [
        ProductOut(
            id=p.id,
            shop_id=p.shop_id,
            shop_name=p.shop.name if p.shop else None,
            name=p.name,
            category=p.category,
            price=float(p.price),
            main_sku_note=p.main_sku_note,
            status=p.status,
            created_at=p.created_at,
        )
        for p in products
    ]
