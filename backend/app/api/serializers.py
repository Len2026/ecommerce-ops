"""常用查询辅助：把 ORM 对象转成响应模型，统一计算派生字段。"""

from __future__ import annotations

from app.models import Product, Shop, SKU
from app.schemas import ProductDetailOut, ProductOut, SKUOut, ShopOut


def shop_out(shop: Shop, product_count: int = 0) -> ShopOut:
    return ShopOut(
        id=shop.id,
        name=shop.name,
        platform=shop.platform,
        product_count=product_count,
        created_at=shop.created_at,
    )


def sku_out(sku: SKU) -> SKUOut:
    return SKUOut(
        id=sku.id,
        product_id=sku.product_id,
        spec_name=sku.spec_name,
        stock=sku.stock,
        stock_threshold=sku.stock_threshold,
        price=float(sku.price),
        is_low_stock=sku.stock < sku.stock_threshold,
    )


def product_out(product: Product) -> ProductOut:
    return ProductOut(
        id=product.id,
        shop_id=product.shop_id,
        shop_name=product.shop.name if product.shop else None,
        name=product.name,
        category=product.category,
        price=float(product.price),
        main_sku_note=product.main_sku_note,
        status=product.status,
        created_at=product.created_at,
    )


def product_detail_out(product: Product) -> ProductDetailOut:
    base = product_out(product)
    return ProductDetailOut(
        **base.model_dump(),
        skus=[sku_out(sku) for sku in sorted(product.skus, key=lambda s: s.id)],
        competitors=[
            {
                "id": c.id,
                "product_id": c.product_id,
                "name": c.name,
                "price": float(c.price),
                "selling_points": c.selling_points,
                "notes": c.notes,
            }
            for c in sorted(product.competitors, key=lambda c: c.id)
        ],
    )
