"""大盘概览与库存预警。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Product, SKU, Shop
from app.schemas import OverviewOut, StockAlertOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=OverviewOut, summary="大盘概览数字")
def overview(db: Session = Depends(get_db)) -> OverviewOut:
    shop_total = int(db.scalar(select(func.count()).select_from(Shop)) or 0)
    product_total = int(db.scalar(select(func.count()).select_from(Product)) or 0)
    on_sale_count = int(
        db.scalar(
            select(func.count()).select_from(Product).where(Product.status == "on_sale")
        )
        or 0
    )
    stock_alert_count = int(
        db.scalar(
            select(func.count()).select_from(SKU).where(SKU.stock < SKU.stock_threshold)
        )
        or 0
    )
    return OverviewOut(
        shop_total=shop_total,
        product_total=product_total,
        on_sale_count=on_sale_count,
        stock_alert_count=stock_alert_count,
    )


@router.get("/stock-alerts", response_model=list[StockAlertOut], summary="库存预警列表")
def stock_alerts(db: Session = Depends(get_db)) -> list[StockAlertOut]:
    rows = db.execute(
        select(SKU, Product, Shop)
        .join(Product, SKU.product_id == Product.id)
        .join(Shop, Product.shop_id == Shop.id)
        .where(SKU.stock < SKU.stock_threshold)
        .order_by(SKU.stock.asc(), SKU.id.asc())
    ).all()
    return [
        StockAlertOut(
            sku_id=sku.id,
            product_id=product.id,
            product_name=product.name,
            shop_name=shop.name,
            spec_name=sku.spec_name,
            stock=sku.stock,
            stock_threshold=sku.stock_threshold,
        )
        for sku, product, shop in rows
    ]
