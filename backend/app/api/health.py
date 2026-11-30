"""健康检查，M0 前后端连通性验收用。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.schemas import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut, summary="健康检查")
def health(db: Session = Depends(get_db)) -> HealthOut:
    db.execute(text("SELECT 1"))
    return HealthOut(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        database="ok",
        env=settings.app_env,
    )
