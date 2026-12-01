"""AI 生成统一入口（对外签名与一期 ai_service 完全一致）。

- AI_MODE=mock（默认）：使用 mock_generators，不加载 openai 依赖；
- AI_MODE=real：延迟导入 real_generators，调用 DashScope 千问；
- 失败由 errors 下的三类异常表达，main.py 统一映射 502。
"""

from __future__ import annotations

from app.ai import mock_generators
from app.core.config import settings
from app.models import (
    AdPlan,
    Asset,
    Competitor,
    CreativePlan,
    Diagnosis,
    MetricRecord,
    Product,
)


def _is_real() -> bool:
    return settings.ai_mode == "real"


def _real():
    # 延迟导入：mock 模式不需要安装/加载 openai
    from app.ai import real_generators

    return real_generators


def generate_diagnosis(product: Product, competitors: list[Competitor]) -> dict:
    if _is_real():
        return _real().generate_diagnosis(product, competitors)
    return mock_generators.generate_diagnosis(product, competitors)


def generate_image_plans(product: Product, diagnosis: Diagnosis) -> list[dict]:
    if _is_real():
        return _real().generate_image_plans(product, diagnosis)
    return mock_generators.generate_image_plans(product, diagnosis)


def generate_video_scripts(product: Product, diagnosis: Diagnosis) -> list[dict]:
    if _is_real():
        return _real().generate_video_scripts(product, diagnosis)
    return mock_generators.generate_video_scripts(product, diagnosis)


def generate_ad_plan(
    product: Product,
    diagnosis: Diagnosis | None,
    approved_assets: list[Asset],
) -> dict:
    if _is_real():
        return _real().generate_ad_plan(product, diagnosis, approved_assets)
    return mock_generators.generate_ad_plan(product, diagnosis, approved_assets)


def generate_review_report(
    product: Product,
    metric: MetricRecord,
    diagnosis: Diagnosis | None,
    confirmed_plans: list[CreativePlan],
    approved_assets: list[Asset],
    ad_plans: list[AdPlan],
) -> dict:
    if _is_real():
        return _real().generate_review_report(
            product, metric, diagnosis, confirmed_plans, approved_assets, ad_plans
        )
    return mock_generators.generate_review_report(
        product, metric, diagnosis, confirmed_plans, approved_assets, ad_plans
    )
