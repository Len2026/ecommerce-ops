"""AI 生成上下文：ORM → 纯 dict，mock 与 real 共用。

这里只做数据整形与格式化，不生成任何文案，也不碰数据库连接。
所有函数必须在请求的 Session 内调用，避免离开 session 后懒加载失败。
"""

from __future__ import annotations

from datetime import datetime

from app.models import AdPlan, Asset, Competitor, CreativePlan, Diagnosis, MetricRecord, Product

# 上下文尺寸上限：避免真实模型输入过长
MAX_ASSETS = 10
MAX_PLANS = 10
MAX_AD_PLANS = 10


def _money(value: float) -> str:
    return f"¥{value:.2f}"


def _split_note(note: str | None) -> list[str]:
    if not note:
        return []
    normalized = note.replace("、", "/").replace("，", "/").replace(",", "/")
    return [part.strip() for part in normalized.split("/") if part.strip()]


def _selling_points_of(diagnosis: Diagnosis | None) -> list[str]:
    if diagnosis is None:
        return []
    rows = diagnosis.selling_point_matrix or []
    points = [
        str(row.get("selling_point", "")).strip()
        for row in rows
        if isinstance(row, dict)
    ]
    return [point for point in points if point]


def _audience_brief(diagnosis: Diagnosis) -> str:
    text = (diagnosis.audience or "").strip()
    return text.split("，")[0] if text else "目标客群"


def _context_of(product: Product, diagnosis: Diagnosis) -> dict:
    """把商品 + 最新诊断提炼成生成创意所需的上下文（mock 文案与 real prompt 共用）。"""
    skus = list(product.skus)
    points = _selling_points_of(diagnosis) or _split_note(product.main_sku_note) or [product.name]
    blockers = [str(item).strip() for item in (diagnosis.conversion_blockers or []) if item]
    directions = [str(item).strip() for item in (diagnosis.optimization_directions or []) if item]
    price_band = (diagnosis.price_band_analysis or "").strip()
    return {
        "price": float(product.price),
        "main_point": points[0],
        "second_point": points[1] if len(points) > 1 else points[0],
        "audience": _audience_brief(diagnosis),
        "blocker": blockers[0] if blockers else "详情页缺少可视化证据",
        "direction": directions[0] if directions else f"聚焦「{points[0]}」单点打透",
        "price_band": price_band.split("。")[0] if price_band else "",
        "sku_count": len(skus),
        "first_spec": skus[0].spec_name if skus else "标准款",
    }


# ---------- prompt 输入上下文 ----------
def product_payload(product: Product) -> dict:
    return {
        "name": product.name,
        "category": product.category,
        "price": float(product.price),
        "main_sku_note": product.main_sku_note or "",
        "status": product.status,
        "skus": [
            {
                "spec_name": sku.spec_name,
                "stock": sku.stock,
                "stock_threshold": sku.stock_threshold,
                "price": float(sku.price),
            }
            for sku in list(product.skus)[:20]
        ],
    }


def competitors_payload(competitors: list[Competitor]) -> list[dict]:
    return [
        {
            "name": competitor.name,
            "price": float(competitor.price),
            "selling_points": competitor.selling_points or "",
            "notes": competitor.notes or "",
        }
        for competitor in competitors[:10]
    ]


def diagnosis_payload(diagnosis: Diagnosis | None) -> dict | None:
    if diagnosis is None:
        return None
    return {
        "audience": diagnosis.audience or "",
        "price_band_analysis": diagnosis.price_band_analysis or "",
        "selling_point_matrix": diagnosis.selling_point_matrix or [],
        "conversion_blockers": diagnosis.conversion_blockers or [],
        "optimization_directions": diagnosis.optimization_directions or [],
    }


def assets_payload(assets: list[Asset]) -> list[dict]:
    """投放素材清单：只暴露 asset_id / 角色建议 / 标签，不让模型输出 url。"""
    payload: list[dict] = []
    for asset in assets[:MAX_ASSETS]:
        task_type = asset.task.type if asset.task else "image"
        payload.append(
            {
                "asset_id": asset.id,
                "type": task_type,
                "suggested_role": "视频素材" if task_type == "video_script" else "图片素材",
                "tags": list(asset.tags or []),
            }
        )
    return payload


def plans_payload(plans: list[CreativePlan]) -> list[dict]:
    payload: list[dict] = []
    for plan in plans[:MAX_PLANS]:
        payload.append(
            {
                "id": plan.id,
                "type": plan.type,
                "status": plan.status,
                "title": plan.title,
                "content": plan.content or {},
            }
        )
    return payload


def ad_plans_payload(plans: list[AdPlan]) -> list[dict]:
    payload: list[dict] = []
    for plan in plans[:MAX_AD_PLANS]:
        payload.append(
            {
                "id": plan.id,
                "decision": plan.decision,
                "reviewer": plan.reviewer,
                "reviewed_at": plan.reviewed_at.isoformat(timespec="seconds")
                if plan.reviewed_at
                else None,
                "remark": plan.remark,
                "budget_note": plan.budget_note,
            }
        )
    return payload


def metric_payload(metric: MetricRecord) -> dict:
    return {
        "period_note": metric.period_note,
        "gmv": float(metric.gmv),
        "impressions": metric.impressions,
        "clicks": metric.clicks,
        "conversions": metric.conversions,
        "ctr": float(metric.ctr),
        "cvr": float(metric.cvr),
        "roi": float(metric.roi),
        "target_gmv": float(metric.target_gmv),
        "target_ctr": float(metric.target_ctr),
        "target_cvr": float(metric.target_cvr),
    }


def assets_for_report(approved_assets: list[Asset]) -> list[dict]:
    return [
        {"asset_id": asset.id, "url": asset.url, "tags": list(asset.tags or [])}
        for asset in approved_assets[:MAX_ASSETS]
    ]


# ---------- 复盘报告的服务端骨架（数值与清单全部以 DB 为准） ----------
def _fmt_money(value: float) -> str:
    return f"¥{value:.2f}"


def _fmt_pct(value: float) -> str:
    return f"{value:.2f}%"


def _comparison_row(metric: str, actual: float, target: float, formatter) -> dict:
    if target > 0:
        diff = (actual - target) / target * 100
        return {
            "metric": metric,
            "target": formatter(target),
            "actual": formatter(actual),
            "diff": f"{diff:+.1f}%",
            "status": "达标" if actual >= target else "未达标",
        }
    return {
        "metric": metric,
        "target": "—",
        "actual": formatter(actual),
        "diff": "—",
        "status": "无目标",
    }


def review_skeleton(
    product: Product,
    metric: MetricRecord,
    diagnosis: Diagnosis | None,
    confirmed_plans: list[CreativePlan],
    approved_assets: list[Asset],
    ad_plans: list[AdPlan],
) -> dict:
    """生成与一期完全同构的五段骨架；attribution / action_items 由调用方填入。"""
    gmv = float(metric.gmv)
    ctr = float(metric.ctr)
    cvr = float(metric.cvr)
    roi = float(metric.roi)
    target_gmv = float(metric.target_gmv)
    target_ctr = float(metric.target_ctr)
    target_cvr = float(metric.target_cvr)

    points = _selling_points_of(diagnosis)
    if not points:
        points = _split_note(product.main_sku_note) or [product.name]
    blockers = [
        str(item).strip() for item in (diagnosis.conversion_blockers or []) if item
    ] if diagnosis is not None else []

    comparison = [
        _comparison_row("GMV", gmv, target_gmv, _fmt_money),
        _comparison_row("CTR", ctr, target_ctr, _fmt_pct),
        _comparison_row("CVR", cvr, target_cvr, _fmt_pct),
        {
            "metric": "ROI",
            "target": "—",
            "actual": f"{roi:.2f}",
            "diff": "—",
            "status": "仅记录",
        },
    ]

    approved_ad_plans = [plan for plan in ad_plans if plan.decision == "approved"]
    rejected_ad_plans = [plan for plan in ad_plans if plan.decision == "rejected"]

    return {
        "generated_at": datetime.utcnow().isoformat(timespec="seconds"),
        "overview": {
            "product_name": product.name,
            "category": product.category,
            "price": _fmt_money(float(product.price)),
            "main_sku": product.main_sku_note or "未填写",
            "competitor_summary": "；".join(
                f"{c.name}（{_fmt_money(float(c.price))}）" for c in product.competitors
            )
            or "暂无竞品录入",
        },
        "diagnosis_summary": {
            "diagnosis_id": diagnosis.id if diagnosis is not None else None,
            "audience": diagnosis.audience if diagnosis is not None else "暂无诊断",
            "selling_points": points,
            "blockers": blockers,
            "price_competitiveness": (
                (diagnosis.price_band_analysis or "").split("。")[0]
                if diagnosis is not None
                else "暂无价格带结论"
            ),
        },
        "assets_summary": {
            "image_plans": [
                {"id": plan.id, "title": plan.title}
                for plan in confirmed_plans
                if plan.type == "image"
            ],
            "video_scripts": [
                {"id": plan.id, "title": plan.title}
                for plan in confirmed_plans
                if plan.type == "video_script"
            ],
            "approved_assets": assets_for_report(approved_assets),
            "note": "仅统计已确认创意方案与已审核通过且未归档的素材",
        },
        "ad_experiment": {
            "approved_count": len(approved_ad_plans),
            "rejected_count": len(rejected_ad_plans),
            "records": [
                {
                    "id": plan.id,
                    "decision": plan.decision,
                    "reviewer": plan.reviewer,
                    "reviewed_at": plan.reviewed_at.isoformat(timespec="seconds")
                    if plan.reviewed_at
                    else None,
                    "remark": plan.remark,
                    "budget_note": plan.budget_note,
                }
                for plan in ad_plans[:MAX_AD_PLANS]
            ],
        },
        "performance_review": {
            "period_note": metric.period_note,
            "metrics": {
                "gmv": gmv,
                "impressions": metric.impressions,
                "clicks": metric.clicks,
                "conversions": metric.conversions,
                "ctr": ctr,
                "cvr": cvr,
                "roi": roi,
            },
            "targets": {
                "target_gmv": target_gmv,
                "target_ctr": target_ctr,
                "target_cvr": target_cvr,
            },
            "comparison": comparison,
            "attribution": "",
            "action_items": [],
        },
    }
