"""M0 示例数据：防晒衣场景（SPEC 第 11 节）。重复启动不会重复写入。"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Competitor, Product, SKU, Shop


def seed_if_empty(db: Session) -> bool:
    """库里有店铺数据时直接跳过，返回是否执行了 seed。"""
    if db.scalar(select(func.count()).select_from(Shop)):
        return False

    shop = Shop(name="示例服饰店", platform="淘宝")
    db.add(shop)
    db.flush()

    product = Product(
        shop_id=shop.id,
        name="夏季防晒衣",
        category="服饰",
        price=Decimal("129.00"),
        main_sku_note="凉感防晒面料 / UPF50+ / 冰丝透气",
        status="on_sale",
    )
    db.add(product)
    db.flush()

    db.add_all(
        [
            SKU(
                product_id=product.id,
                spec_name="象牙白 / M",
                stock=120,
                stock_threshold=10,
                price=Decimal("129.00"),
            ),
            # 故意低于阈值 10，用于演示大盘库存预警
            SKU(
                product_id=product.id,
                spec_name="雾霾蓝 / L",
                stock=5,
                stock_threshold=10,
                price=Decimal("129.00"),
            ),
            SKU(
                product_id=product.id,
                spec_name="藏青 / XL",
                stock=64,
                stock_threshold=10,
                price=Decimal("139.00"),
            ),
        ]
    )

    db.add(
        Competitor(
            product_id=product.id,
            name="某头部品牌 防晒衣 Pro",
            price=Decimal("159.00"),
            selling_points="UPF50+ 防晒指数高、版型多、直播曝光大",
            notes="透气性差，夏天闷汗（可对标的竞品痛点）",
        )
    )

    db.commit()
    return True
