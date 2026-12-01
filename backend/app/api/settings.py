"""系统配置页：模型接口占位参数、任务队列参数、平台授权脱敏展示。

红线：不接收也不保存任何明文密码 / Cookie，只存接入标识与脱敏状态。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config_store
from app.auth import require_admin
from app.db import get_db
from app.models import PlatformCredential, Shop, User
from app.schemas import (
    PlatformCredentialIn,
    PlatformCredentialOut,
    ProviderSettings,
    QueueSettings,
    SettingsOut,
    SettingsPayload,
)

router = APIRouter(prefix="/settings", tags=["settings"])


def _mask(label: str) -> str:
    text = (label or "").strip()
    if not text:
        return "—"
    if len(text) <= 4:
        return "*" * len(text)
    return f"{text[:2]}{'*' * (len(text) - 4)}{text[-2:]}"


def _credential_out(credential: PlatformCredential, shop: Shop) -> PlatformCredentialOut:
    return PlatformCredentialOut(
        id=credential.id,
        shop_id=credential.shop_id,
        shop_name=shop.name,
        platform=credential.platform,
        auth_label_masked=_mask(credential.auth_label),
        masked_status=credential.masked_status,
        created_at=credential.created_at,
    )


def _read_settings(db: Session) -> SettingsOut:
    return SettingsOut(
        llm=ProviderSettings(
            **config_store.get_config(db, config_store.PROVIDER_KEYS["llm"], config_store.PROVIDER_DEFAULTS["llm"])
        ),
        image=ProviderSettings(
            **config_store.get_config(db, config_store.PROVIDER_KEYS["image"], config_store.PROVIDER_DEFAULTS["image"])
        ),
        video=ProviderSettings(
            **config_store.get_config(db, config_store.PROVIDER_KEYS["video"], config_store.PROVIDER_DEFAULTS["video"])
        ),
        queue=QueueSettings(**config_store.get_queue_params(db)),
    )


@router.get("", response_model=SettingsOut, summary="读取系统配置")
def get_settings(db: Session = Depends(get_db)) -> SettingsOut:
    return _read_settings(db)


@router.put("", response_model=SettingsOut, summary="保存系统配置")
def save_settings(
    payload: SettingsPayload,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> SettingsOut:
    config_store.save_config(db, config_store.PROVIDER_KEYS["llm"], payload.llm.model_dump())
    config_store.save_config(db, config_store.PROVIDER_KEYS["image"], payload.image.model_dump())
    config_store.save_config(db, config_store.PROVIDER_KEYS["video"], payload.video.model_dump())
    config_store.save_config(db, config_store.QUEUE_KEY, payload.queue.model_dump())
    return _read_settings(db)


@router.get(
    "/platforms",
    response_model=list[PlatformCredentialOut],
    summary="平台授权占位列表（只返回脱敏标识）",
)
def list_platforms(db: Session = Depends(get_db)) -> list[PlatformCredentialOut]:
    rows = db.execute(
        select(PlatformCredential, Shop)
        .join(Shop, PlatformCredential.shop_id == Shop.id)
        .order_by(PlatformCredential.id)
    ).all()
    return [_credential_out(credential, shop) for credential, shop in rows]


@router.post(
    "/platforms",
    response_model=PlatformCredentialOut,
    status_code=status.HTTP_201_CREATED,
    summary="保存平台授权占位（仅接入标识 + 脱敏状态）",
)
def save_platform(
    payload: PlatformCredentialIn,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> PlatformCredentialOut:
    shop = db.get(Shop, payload.shop_id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="店铺不存在")

    credential = db.execute(
        select(PlatformCredential).where(PlatformCredential.shop_id == shop.id)
    ).scalars().first()
    if credential is None:
        credential = PlatformCredential(shop_id=shop.id, platform=shop.platform)
        db.add(credential)

    credential.platform = shop.platform
    credential.auth_label = payload.auth_label.strip()
    credential.masked_status = payload.masked_status
    db.commit()
    db.refresh(credential)
    return _credential_out(credential, shop)
