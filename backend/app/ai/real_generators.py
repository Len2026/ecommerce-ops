"""真实模型生成器（DashScope / 千问）。

五个函数签名与返回结构与 mock 完全一致；本模块只在 AI_MODE=real 时被延迟导入，
mock 模式不会加载 openai 依赖。
"""

from __future__ import annotations

from app.ai import context, contracts, llm_client, prompts
from app.models import AdPlan, Asset, Competitor, CreativePlan, Diagnosis, MetricRecord, Product

ALLOWED_ROLES = {"主图", "辅图", "视频素材"}


def generate_diagnosis(product: Product, competitors: list[Competitor]) -> dict:
    ctx = {
        "product": context.product_payload(product),
        "competitors": context.competitors_payload(competitors),
    }
    content = llm_client.chat_json(
        "diagnosis",
        prompts.diagnosis_messages(ctx),
        contracts.DiagnosisContent.model_validate,
    )
    return content.model_dump()


def generate_image_plans(product: Product, diagnosis: Diagnosis) -> list[dict]:
    ctx = {
        "product": context.product_payload(product),
        "diagnosis": context.diagnosis_payload(diagnosis),
    }
    batch = llm_client.chat_json(
        "image_plans",
        prompts.image_plan_messages(ctx),
        contracts.ImagePlanBatch.model_validate,
    )
    return [
        {"title": item.title, "content": item.content.model_dump()} for item in batch.root
    ]


def generate_video_scripts(product: Product, diagnosis: Diagnosis) -> list[dict]:
    ctx = {
        "product": context.product_payload(product),
        "diagnosis": context.diagnosis_payload(diagnosis),
    }
    batch = llm_client.chat_json(
        "video_scripts",
        prompts.video_script_messages(ctx),
        contracts.VideoScriptBatch.model_validate,
    )
    return [
        {"title": item.title, "content": item.content.model_dump()} for item in batch.root
    ]


def generate_ad_plan(
    product: Product,
    diagnosis: Diagnosis | None,
    approved_assets: list[Asset],
) -> dict:
    ctx = {
        "product": context.product_payload(product),
        "diagnosis": context.diagnosis_payload(diagnosis),
        "assets": context.assets_payload(approved_assets),
    }
    content = llm_client.chat_json(
        "ad_plan",
        prompts.ad_plan_messages(ctx),
        contracts.AdPlanContent.model_validate,
    )

    # 服务端二次过滤：模型只能引用清单内素材，url 由服务端回填
    url_by_id = {asset.id: asset.url for asset in approved_assets}
    combo: list[dict] = []
    used: set[int] = set()
    for choice in content.material_combo:
        if choice.asset_id not in url_by_id or choice.asset_id in used:
            continue
        role = choice.role.strip()
        if role not in ALLOWED_ROLES:
            role = "主图"
        combo.append(
            {"asset_id": choice.asset_id, "url": url_by_id[choice.asset_id], "role": role}
        )
        used.add(choice.asset_id)
        if len(combo) >= 3:
            break

    budget_note = content.budget_note.strip()
    if not combo and approved_assets:
        budget_note += "（提示：当前没有可用的已审核素材组合，建议先补充素材再投放。）"

    return {
        "audience": content.audience.strip(),
        "bid_strategy": content.bid_strategy.strip(),
        "budget_note": budget_note,
        "material_combo": combo,
    }


def generate_review_report(
    product: Product,
    metric: MetricRecord,
    diagnosis: Diagnosis | None,
    confirmed_plans: list[CreativePlan],
    approved_assets: list[Asset],
    ad_plans: list[AdPlan],
) -> dict:
    skeleton = context.review_skeleton(
        product, metric, diagnosis, confirmed_plans, approved_assets, ad_plans
    )
    performance = skeleton["performance_review"]
    ctx = {
        "product": context.product_payload(product),
        "diagnosis": context.diagnosis_payload(diagnosis),
        "performance": {
            "period_note": performance["period_note"],
            "metrics": performance["metrics"],
            "targets": performance["targets"],
            "comparison": performance["comparison"],
        },
        "plans": context.plans_payload(confirmed_plans),
        "assets": context.assets_payload(approved_assets),
        "ad_plans": context.ad_plans_payload(ad_plans),
    }
    narrative = llm_client.chat_json(
        "review_report",
        prompts.review_narrative_messages(ctx),
        contracts.ReviewNarrative.model_validate,
    )

    performance["attribution"] = narrative.attribution.strip()
    performance["action_items"] = [item.strip() for item in narrative.action_items]

    # 最终结构必须与一期五段完全同构
    return contracts.ReviewReportContent.model_validate(skeleton).model_dump()
