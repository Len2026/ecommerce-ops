"""后端入口：uvicorn main:app --reload --port 8000"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.ai.errors import LLMError
from app.api import (
    ad_plans,
    assets,
    auth as auth_api,
    competitors,
    creative_plans,
    dashboard,
    diagnoses,
    health,
    imports,
    metrics,
    products,
    review_reports,
    settings as settings_api,
    shops,
    skus,
)
from app.auth import get_current_user
from app.core.config import settings
from app.db import SessionLocal, init_db
from app.seed import seed_if_empty, seed_users
from app.task_runner import enqueue, recover_tasks, start_runner, stop_runner

logger = logging.getLogger("app.main")

DEFAULT_JWT_SECRET = "dev-insecure-secret-change-me-32bytes-min"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        created = seed_if_empty(db)
        created_users = seed_users(db)
        pending_ids = recover_tasks(db)
    if created:
        print("[seed] 已写入防晒衣示例数据")
    if created_users:
        print(f"[seed] 已创建演示账号：{', '.join(created_users)}")
    if settings.jwt_secret == DEFAULT_JWT_SECRET:
        logger.warning("JWT_SECRET 未配置，正在使用开发默认密钥；生产环境必须设置环境变量")
    for task_id in pending_ids:
        enqueue(task_id)
    start_runner()
    try:
        yield
    finally:
        stop_runner()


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

# 真实生图落盘目录：通过静态路由对外提供（前端直接使用 Asset.url）
settings.assets_files_dir.mkdir(parents=True, exist_ok=True)
app.mount(
    "/api/assets-files",
    StaticFiles(directory=str(settings.assets_files_dir)),
    name="assets-files",
)


@app.exception_handler(LLMError)
async def llm_error_handler(_request, exc: LLMError) -> JSONResponse:
    """AI 生成失败统一 502；其他异常照常交由 FastAPI 默认处理。"""
    return JSONResponse(status_code=502, content={"detail": str(exc)})

# 公开接口：health 与 login
app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(auth_api.router, prefix=settings.api_prefix)

# 业务接口：除上述外一律要求登录
auth_required = [Depends(get_current_user)]
app.include_router(dashboard.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(shops.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(products.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(skus.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(competitors.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(diagnoses.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(creative_plans.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(assets.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(ad_plans.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(metrics.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(review_reports.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(imports.router, prefix=settings.api_prefix, dependencies=auth_required)
app.include_router(settings_api.router, prefix=settings.api_prefix, dependencies=auth_required)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"service": settings.app_name, "docs": "/docs", "api": settings.api_prefix}
