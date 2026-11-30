"""商品 CRUD（含只读列表，M0 已开放）。"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.serializers import product_detail_out, product_out
from app.db import get_db
from app.models import Product, Shop
from app.schemas import OkOut, ProductCreate, ProductDetailOut, ProductOut, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])


def _require_shop(db: Session, shop_id: int) -> Shop:
    shop = db.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="所属店铺不存在")
    return shop


def _load_product(db: Session, product_id: int) -> Product:
    product = db.execute(
        select(Product)
        .options(
            joinedload(Product.shop),
            selectinload(Product.skus),
            selectinload(Product.competitors),
        )
        .where(Product.id == product_id)
    ).unique().scalar_one_or_none()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


@router.get("", response_model=list[ProductOut], summary="商品列表")
def list_products(
    shop_id: int | None = Query(default=None, description="按店铺过滤"),
    keyword: str | None = Query(default=None, description="按商品名模糊搜索"),
    status_filter: str | None = Query(default=None, alias="status", description="on_sale / paused"),
    db: Session = Depends(get_db),
) -> list[ProductOut]:
    stmt = select(Product).options(joinedload(Product.shop)).order_by(Product.id)
    if shop_id is not None:
        stmt = stmt.where(Product.shop_id == shop_id)
    if keyword:
        stmt = stmt.where(Product.name.contains(keyword.strip()))
    if status_filter:
        stmt = stmt.where(Product.status == status_filter)
    products = db.execute(stmt).unique().scalars().all()
    return [product_out(p) for p in products]


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED, summary="新建商品")
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> ProductOut:
    _require_shop(db, payload.shop_id)
    product = Product(
        shop_id=payload.shop_id,
        name=payload.name.strip(),
        category=payload.category.strip() or "未分类",
        price=Decimal(str(payload.price)),
        main_sku_note=payload.main_sku_note,
        status=payload.status,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product_out(product)


@router.get("/{product_id}", response_model=ProductDetailOut, summary="商品详情（含 SKU 与竞品）")
def get_product(product_id: int, db: Session = Depends(get_db)) -> ProductDetailOut:
    return product_detail_out(_load_product(db, product_id))


@router.put("/{product_id}", response_model=ProductOut, summary="更新商品")
def update_product(
    product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)
) -> ProductOut:
    product = _load_product(db, product_id)
    data = payload.model_dump(exclude_unset=True)

    if "shop_id" in data and data["shop_id"] is not None:
        _require_shop(db, data["shop_id"])
    if "price" in data and data["price"] is not None:
        data["price"] = Decimal(str(data["price"]))
    if data.get("category"):
        data["category"] = data["category"].strip() or "未分类"
    if isinstance(data.get("name"), str):
        data["name"] = data["name"].strip()

    for field, value in data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product_out(product)


@router.delete("/{product_id}", response_model=OkOut, summary="删除商品（级联删除 SKU 与竞品）")
def delete_product(product_id: int, db: Session = Depends(get_db)) -> OkOut:
    product = _load_product(db, product_id)
    db.delete(product)
    db.commit()
    return OkOut()
