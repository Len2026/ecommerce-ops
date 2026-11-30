"""后端入口：uvicorn main:app --reload --port 8000"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    competitors,
    creative_plans,
    dashboard,
    diagnoses,
    health,
    products,
    shops,
    skus,
)
from app.core.config import settings
from app.db import SessionLocal, init_db
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        created = seed_if_empty(db)
    if created:
        print("[seed] 已写入防晒衣示例数据")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="电商运营助手（一期 Mock 版）",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(dashboard.router, prefix=settings.api_prefix)
app.include_router(shops.router, prefix=settings.api_prefix)
app.include_router(products.router, prefix=settings.api_prefix)
app.include_router(skus.router, prefix=settings.api_prefix)
app.include_router(competitors.router, prefix=settings.api_prefix)
app.include_router(diagnoses.router, prefix=settings.api_prefix)
app.include_router(creative_plans.router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"service": settings.app_name, "docs": "/docs", "api": settings.api_prefix}
