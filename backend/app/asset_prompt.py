"""真实生图的 prompt 构造：优先用关联创意方案，否则用商品 + 最新诊断。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CreativePlan, Diagnosis, Product


def build_image_prompt(db: Session, task) -> str:
    product = db.get(Product, task.product_id)
    plan = db.get(CreativePlan, task.plan_id) if task.plan_id else None
    diagnosis = db.execute(
        select(Diagnosis)
        .where(Diagnosis.product_id == task.product_id)
        .order_by(Diagnosis.id.desc())
    ).scalars().first()

    parts: list[str] = []
    if plan is not None:
        content = plan.content or {}
        parts.append(f"电商商品主图，方案：{plan.title}")
        for key, label in (
            ("layout", "构图"),
            ("headline", "文案"),
            ("selling_point", "主打卖点"),
            ("visual_suggestion", "视觉建议"),
        ):
            value = str(content.get(key) or "").strip()
            if value:
                parts.append(f"{label}：{value}")
    else:
        parts.append("电商商品主图，干净背景，突出商品质感，适合首图")

    if product is not None:
        parts.append(f"商品：{product.name}（{product.category}），售价 ¥{float(product.price):.2f}")
        if product.main_sku_note:
            parts.append(f"主推说明：{product.main_sku_note}")

    if plan is None and diagnosis is not None:
        points = [
            str(row.get("selling_point", "")).strip()
            for row in (diagnosis.selling_point_matrix or [])
            if isinstance(row, dict)
        ]
        points = [point for point in points if point]
        if points:
            parts.append("核心卖点：" + "、".join(points[:3]))

    return "；".join(parts)[:800]
