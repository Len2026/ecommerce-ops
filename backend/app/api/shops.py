"""店铺 CRUD。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.serializers import shop_out
from app.db import get_db
from app.models import Product, Shop
from app.schemas import OkOut, ShopCreate, ShopOut, ShopUpdate

router = APIRouter(prefix="/shops", tags=["shops"])


def _get_shop(db: Session, shop_id: int) -> Shop:
    shop = db.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="店铺不存在")
    return shop


def _product_count(db: Session, shop_id: int) -> int:
    return int(db.scalar(select(func.count()).select_from(Product).where(Product.shop_id == shop_id)) or 0)


@router.get("", response_model=list[ShopOut], summary="店铺列表")
def list_shops(db: Session = Depends(get_db)) -> list[ShopOut]:
    rows = db.execute(
        select(Shop, func.count(Product.id))
        .outerjoin(Product, Product.shop_id == Shop.id)
        .group_by(Shop.id)
        .order_by(Shop.id)
    ).all()
    return [shop_out(shop, int(count)) for shop, count in rows]


@router.post("", response_model=ShopOut, status_code=status.HTTP_201_CREATED, summary="新建店铺")
def create_shop(payload: ShopCreate, db: Session = Depends(get_db)) -> ShopOut:
    shop = Shop(name=payload.name.strip(), platform=payload.platform.strip())
    db.add(shop)
    db.commit()
    db.refresh(shop)
    return shop_out(shop, 0)


@router.get("/{shop_id}", response_model=ShopOut, summary="店铺详情")
def get_shop(shop_id: int, db: Session = Depends(get_db)) -> ShopOut:
    shop = _get_shop(db, shop_id)
    return shop_out(shop, _product_count(db, shop.id))


@router.put("/{shop_id}", response_model=ShopOut, summary="更新店铺")
def update_shop(shop_id: int, payload: ShopUpdate, db: Session = Depends(get_db)) -> ShopOut:
    shop = _get_shop(db, shop_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(shop, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(shop)
    return shop_out(shop, _product_count(db, shop.id))


@router.delete("/{shop_id}", response_model=OkOut, summary="删除店铺")
def delete_shop(shop_id: int, db: Session = Depends(get_db)) -> OkOut:
    shop = _get_shop(db, shop_id)
    if _product_count(db, shop.id) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该店铺下还有商品，请先删除或转移商品后再删除店铺",
        )
    db.delete(shop)
    db.commit()
    return OkOut()
