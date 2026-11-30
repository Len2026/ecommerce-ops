"""M0 响应模型，只覆盖已经开放的接口。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    database: str
    env: str


class ShopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    platform: str
    created_at: datetime


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    shop_name: str | None = None
    name: str
    category: str
    price: float
    main_sku_note: str | None = None
    status: str
    created_at: datetime
