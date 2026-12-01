"""库存流水写入（同一事务内由调用方 commit）。"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import StockMovement

MOVEMENT_REASONS = {"create", "manual", "import", "adjust"}


def record_stock_movement(
    db: Session,
    *,
    sku_id: int,
    delta: int,
    stock_before: int,
    stock_after: int,
    reason: str,
    operator: str | None,
) -> StockMovement:
    if reason not in MOVEMENT_REASONS:
        raise ValueError(f"未知的库存流水原因：{reason}")
    if stock_after < 0:
        raise ValueError("库存不能为负数")
    movement = StockMovement(
        sku_id=sku_id,
        delta=delta,
        stock_before=stock_before,
        stock_after=stock_after,
        reason=reason,
        operator=(operator or "system").strip() or "system",
    )
    db.add(movement)
    return movement
