"""SKU 增删改查 + 库存流水 + 平台规格映射。SKU 永远从属某个商品。"""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.serializers import (
    platform_mapping_out,
    sku_out,
    stock_movement_out,
)
from app.auth import get_current_user
from app.db import get_db
from app.inventory import record_stock_movement
from app.models import Product, SKU, SkuPlatformMapping, StockMovement, User
from app.schemas import (
    OkOut,
    PlatformMappingCreate,
    PlatformMappingOut,
    SKUCreate,
    SKUOut,
    SKUUpdate,
    StockMovementOut,
)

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
    summary="新增 SKU（写 create 流水）",
)
def create_sku(
    product_id: int,
    payload: SKUCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SKUOut:
    _require_product(db, product_id)
    sku = SKU(
        product_id=product_id,
        spec_name=payload.spec_name.strip(),
        stock=payload.stock,
        stock_threshold=payload.stock_threshold,
        price=Decimal(str(payload.price)),
    )
    db.add(sku)
    db.flush()
    record_stock_movement(
        db,
        sku_id=sku.id,
        delta=sku.stock,
        stock_before=0,
        stock_after=sku.stock,
        reason="create",
        operator=current_user.username,
    )
    db.commit()
    db.refresh(sku)
    return sku_out(sku)


@router.put("/skus/{sku_id}", response_model=SKUOut, summary="更新 SKU（改库存写 manual 流水）")
def update_sku(
    sku_id: int,
    payload: SKUUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SKUOut:
    sku = _get_sku(db, sku_id)
    data = payload.model_dump(exclude_unset=True)
    if "price" in data and data["price"] is not None:
        data["price"] = Decimal(str(data["price"]))
    if isinstance(data.get("spec_name"), str):
        data["spec_name"] = data["spec_name"].strip()

    stock_before = sku.stock
    for field, value in data.items():
        setattr(sku, field, value)

    if sku.stock < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="库存不能为负数"
        )
    if sku.stock != stock_before:
        record_stock_movement(
            db,
            sku_id=sku.id,
            delta=sku.stock - stock_before,
            stock_before=stock_before,
            stock_after=sku.stock,
            reason="manual",
            operator=current_user.username,
        )
    db.commit()
    db.refresh(sku)
    return sku_out(sku)


@router.delete("/skus/{sku_id}", response_model=OkOut, summary="删除 SKU")
def delete_sku(sku_id: int, db: Session = Depends(get_db)) -> OkOut:
    sku = _get_sku(db, sku_id)
    db.delete(sku)
    db.commit()
    return OkOut()


@router.get(
    "/skus/{sku_id}/movements",
    response_model=list[StockMovementOut],
    summary="库存流水（最新在前）",
)
def list_stock_movements(
    sku_id: int, db: Session = Depends(get_db)
) -> list[StockMovementOut]:
    _get_sku(db, sku_id)
    rows = db.execute(
        select(StockMovement)
        .where(StockMovement.sku_id == sku_id)
        .order_by(StockMovement.id.desc())
    ).scalars().all()
    return [stock_movement_out(item) for item in rows]


@router.get(
    "/skus/{sku_id}/mappings",
    response_model=list[PlatformMappingOut],
    summary="SKU 平台规格映射列表",
)
def list_platform_mappings(
    sku_id: int, db: Session = Depends(get_db)
) -> list[PlatformMappingOut]:
    _get_sku(db, sku_id)
    rows = db.execute(
        select(SkuPlatformMapping)
        .where(SkuPlatformMapping.sku_id == sku_id)
        .order_by(SkuPlatformMapping.id)
    ).scalars().all()
    return [platform_mapping_out(item) for item in rows]


def _mapping_conflict(
    db: Session, sku_id: int, platform: str, spec_name: str
) -> str | None:
    same_sku = db.execute(
        select(SkuPlatformMapping).where(
            SkuPlatformMapping.sku_id == sku_id,
            SkuPlatformMapping.platform == platform,
        )
    ).scalars().first()
    if same_sku is not None:
        return f"该 SKU 在「{platform}」已有映射，请先删除再新增"

    same_spec = db.execute(
        select(SkuPlatformMapping).where(
            SkuPlatformMapping.platform == platform,
            SkuPlatformMapping.platform_spec_name == spec_name,
        )
    ).scalars().first()
    if same_spec is not None:
        return f"「{platform}」下已存在相同外部编码「{spec_name}」"
    return None


@router.post(
    "/skus/{sku_id}/mappings",
    response_model=PlatformMappingOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增平台规格映射",
)
def create_platform_mapping(
    sku_id: int,
    payload: PlatformMappingCreate,
    db: Session = Depends(get_db),
) -> PlatformMappingOut:
    _get_sku(db, sku_id)
    platform = payload.platform.strip()
    spec_name = payload.platform_spec_name.strip()
    conflict = _mapping_conflict(db, sku_id, platform, spec_name)
    if conflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=conflict)

    mapping = SkuPlatformMapping(
        sku_id=sku_id, platform=platform, platform_spec_name=spec_name
    )
    db.add(mapping)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该平台映射已存在（同 SKU 同平台或同平台同外部编码唯一）",
        ) from exc
    db.refresh(mapping)
    return platform_mapping_out(mapping)


@router.delete("/platform-mappings/{mapping_id}", response_model=OkOut, summary="删除平台映射")
def delete_platform_mapping(mapping_id: int, db: Session = Depends(get_db)) -> OkOut:
    mapping = db.get(SkuPlatformMapping, mapping_id)
    if mapping is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="平台映射不存在")
    db.delete(mapping)
    db.commit()
    return OkOut()
