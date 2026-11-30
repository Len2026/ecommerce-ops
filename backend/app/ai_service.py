"""AI 内容生成服务（一期全部 Mock）。

MOCK：本模块用模板 + 当前商品/竞品的真实字段拼装结构化假数据，不接任何真实大模型，
不要求 API Key。二期只需把 generate_* 内部替换为真实 LLM 调用，返回结构保持不变，
前端与表结构都不用改。
"""

from __future__ import annotations

import random
import time
from datetime import datetime

from app.models import AdPlan, Asset, Competitor, CreativePlan, Diagnosis, MetricRecord, Product

MOCK_DELAY_RANGE = (0.5, 1.0)


def _money(value: float) -> str:
    return f"¥{value:.2f}"


def _split_note(note: str | None) -> list[str]:
    if not note:
        return []
    normalized = note.replace("、", "/").replace("，", "/").replace(",", "/")
    return [part.strip() for part in normalized.split("/") if part.strip()]


def generate_diagnosis(product: Product, competitors: list[Competitor]) -> dict:
    """生成 SPEC 6.1 要求的五块结构化诊断。"""
    # MOCK：模拟模型推理耗时，二期替换为真实调用
    time.sleep(random.uniform(*MOCK_DELAY_RANGE))

    price = float(product.price)
    prices = [float(c.price) for c in competitors if float(c.price) > 0]
    average_price = sum(prices) / len(prices) if prices else 0.0
    lowest_price = min(prices) if prices else 0.0
    diff_pct = ((price - average_price) / average_price * 100) if average_price else 0.0

    competitor_names = "、".join(c.name for c in competitors) or "（暂无竞品录入）"
    competitor_notes = [
        f"{c.name}：{c.notes.strip()}" for c in competitors if c.notes
    ]
    note_points = _split_note(product.main_sku_note) or [product.name]
    skus = list(product.skus)
    low_stock_specs = [s.spec_name for s in skus if s.stock < s.stock_threshold]
    is_sunscreen = "防晒" in product.name

    # 1. 目标客群
    if is_sunscreen:
        audience = (
            f"{product.category}品类中 20-35 岁通勤 + 户外场景用户为主，关注 UPF 防晒指数与上身体感；"
            f"本品「{product.name}」售价 {_money(price)}，与竞品（{competitor_names}）同处中端价格带，"
            f"人群多在搜索结果页与短视频种草环节做参数比价，决策依赖「防晒力 + 凉感透气」双重证据。"
        )
    else:
        audience = (
            f"{product.category}品类中 25-40 岁注重实用与性价比的用户为主；"
            f"本品「{product.name}」售价 {_money(price)}，竞品为（{competitor_names}），"
            f"人群决策看重核心功能参数与真实使用场景反馈，对价格差异敏感。"
        )

    # 2. 价格带分析
    if competitors and average_price:
        position = "低于" if diff_pct < 0 else "高于"
        price_band_analysis = (
            f"本品售价 {_money(price)}；竞品均价 {_money(average_price)}，"
            f"{position}竞品均价 {abs(diff_pct):.1f}%（竞品最低价 {_money(lowest_price)}）。"
            f"价格判断：处于中端价格带，"
            + (
                "具备以价换量空间，但价格优势尚未在主图与详情页形成明确锚点。"
                if diff_pct < 0
                else "需要额外价值证据支撑溢价，否则易被低价竞品分流。"
            )
        )
    else:
        price_band_analysis = (
            f"本品售价 {_money(price)}，当前未录入有效竞品价格，价格带结论待补录竞品后复核。"
            f"初步判断：该定价处于{product.category}品类中端区间，建议补充 1-2 个直接竞品做对标。"
        )

    # 3. 核心卖点矩阵
    selling_point_matrix: list[dict] = []
    first_competitor = competitors[0] if competitors else None
    for point in note_points[:3]:
        selling_point_matrix.append(
            {
                "selling_point": point,
                "evidence": f"商品档案主推说明「{product.main_sku_note}」；当前 {len(skus)} 个 SKU 规格可承载该卖点。",
                "vs_competitor": (
                    f"竞品「{first_competitor.name}」主打「{(first_competitor.selling_points or '未填写').strip()}」，"
                    f"未在公开信息中强调「{point}」。"
                    if first_competitor
                    else "暂无竞品对照数据，建议补录竞品卖点后复核差异。"
                ),
            }
        )

    if is_sunscreen:
        selling_point_matrix.append(
            {
                "selling_point": "凉感透气",
                "evidence": (
                    "竞品痛点集中在透气性："
                    + ("；".join(competitor_notes) if competitor_notes else "竞品未披露透气表现")
                    + "。本品以凉感面料作为差异化突破口。"
                ),
                "vs_competitor": "可正面对比竞品闷汗问题，用透气实测/实拍建立可验证差异。",
            }
        )

    if competitors and average_price:
        competitor_name_text = "、".join(c.name for c in competitors)
        if diff_pct < 0:
            selling_point_matrix.append(
                {
                    "selling_point": "价格性价比",
                    "evidence": (
                        f"售价 {_money(price)}，较竞品均价 {_money(average_price)} "
                        f"低 {abs(diff_pct):.1f}%。"
                    ),
                    "vs_competitor": (
                        f"直接对标「{competitor_name_text}」的价格带，适合作为测款期的转化钩子。"
                    ),
                }
            )
        elif diff_pct > 0:
            selling_point_matrix.append(
                {
                    "selling_point": "价格定位（偏高）",
                    "evidence": (
                        f"售价 {_money(price)}，较竞品均价 {_money(average_price)} "
                        f"高 {diff_pct:.1f}%，需用材质与功能证据支撑溢价。"
                    ),
                    "vs_competitor": (
                        f"对标「{competitor_name_text}」处于价格带高位，"
                        "应强调价值差异而非宣称价格优势。"
                    ),
                }
            )
        else:
            selling_point_matrix.append(
                {
                    "selling_point": "价格持平",
                    "evidence": (
                        f"售价 {_money(price)}，与竞品均价 {_money(average_price)} 持平，"
                        "价格不构成差异点。"
                    ),
                    "vs_competitor": (
                        f"与「{competitor_name_text}」同价，需靠卖点与内容表达拉开差异。"
                    ),
                }
            )

    # 4. 转化卡点
    conversion_blockers: list[str] = []
    if competitors:
        for competitor in competitors[:2]:
            if competitor.selling_points:
                conversion_blockers.append(
                    f"竞品「{competitor.name}」在「{competitor.selling_points.strip()}」上已建立认知，"
                    f"本品详情页缺少同维度证据，用户比价后易流失。"
                )
    if average_price:
        conversion_blockers.append(
            f"价格带差 {abs(diff_pct):.1f}% 未在首屏解释，用户无法判断「{product.name}」贵/便宜的理由。"
        )
    if low_stock_specs:
        conversion_blockers.append(
            f"库存卡点：{'、'.join(low_stock_specs)} 库存已低于预警阈值，测款放量时存在断码风险。"
        )
    if not skus:
        conversion_blockers.append("当前商品未配置 SKU，无法承接多规格选择，下单路径不完整。")
    conversion_blockers.append("卖点仍停留在文案层，缺少面料特写、上身实拍等可视化证据支撑。")

    # 5. 优化方向
    optimization_directions: list[str] = []
    if is_sunscreen:
        optimization_directions.append(
            "主打「凉感透气」：主图第一帧同时给出 UPF50+ 与凉感透气证据，详情页加入透气实测与户外实拍，"
            f"正面对比竞品「{first_competitor.name if first_competitor else '同价位竞品'}」闷汗问题。"
        )
    else:
        optimization_directions.append(
            f"聚焦「{note_points[0]}」做单点打透，主图与详情页统一围绕该卖点组织证据链。"
        )
    if average_price:
        optimization_directions.append(
            f"价格锚定：以竞品「{competitors[0].name}」{_money(float(competitors[0].price))} 为参照，"
            f"突出本品 {_money(price)} 的性价比，并用限时券降低决策门槛。"
        )
    optimization_directions.append(
        f"规格与库存：维持 {max(len(skus), 3)} 个规格的价格梯度"
        + (f"，优先补货 {'、'.join(low_stock_specs)}。" if low_stock_specs else "，按周监控库存水位。")
    )
    optimization_directions.append(
        "内容验证：先做 3 组差异化主图 + 3 套短视频脚本的小预算测试，用 CTR 决定主推方向（M3 承接）。"
    )

    return {
        "audience": audience,
        "price_band_analysis": price_band_analysis,
        "selling_point_matrix": selling_point_matrix,
        "conversion_blockers": conversion_blockers,
        "optimization_directions": optimization_directions,
    }


def _selling_points_of(diagnosis: Diagnosis) -> list[str]:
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
    """把商品 + 最新诊断提炼成生成创意所需的上下文。"""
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


def generate_image_plans(product: Product, diagnosis: Diagnosis) -> list[dict]:
    """生成 ≥3 组差异化主图方案（SPEC 6.2）。"""
    # MOCK：模板 + 商品/诊断字段拼装，二期替换为真实多模态模型调用
    time.sleep(random.uniform(*MOCK_DELAY_RANGE))
    ctx = _context_of(product, diagnosis)
    price_text = _money(ctx["price"])
    main_point = ctx["main_point"]
    second_point = ctx["second_point"]
    audience = ctx["audience"]
    blocker = ctx["blocker"]
    direction = ctx["direction"]
    sku_count = ctx["sku_count"]
    first_spec = ctx["first_spec"]

    return [
        {
            "title": f"主图方案 A｜痛点对比式（主打 {main_point}）",
            "content": {
                "layout": "左右 1:1 分屏对比：左侧还原竞品闷汗/失效场景，右侧本品实测画面，中间斜切分隔并加对比标注",
                "headline": f"{main_point}，对比见真章｜{product.name} {price_text}",
                "selling_point": f"{main_point}（诊断卖点矩阵 Top1）",
                "visual_suggestion": (
                    f"户外强光实拍，模特身着「{first_spec}」；右下角贴价格锚点，"
                    f"并针对卡点「{blocker[:40]}」补一张证据小图。执行方向：{direction[:50]}"
                ),
            },
        },
        {
            "title": f"主图方案 B｜卖点信息图式（主打 {second_point}）",
            "content": {
                "layout": "上 2/3 产品平铺主体 + 下 1/3 三宫格卖点图标（材质 / 参数 / 使用场景），底部留白放利益点",
                "headline": f"一张图看懂 {product.name}：{main_point} + {second_point}",
                "selling_point": f"{second_point}（与 {main_point} 组合打透）",
                "visual_suggestion": (
                    f"浅灰渐变背景，三宫格分别放核心参数、面料特写与{audience}的使用场景；"
                    "文案层级控制在 3 行内，适配手机端首屏。"
                ),
            },
        },
        {
            "title": "主图方案 C｜模特场景 + 多规格展示",
            "content": {
                "layout": (
                    f"全身竖构图，模特侧身展示主体，右下角规格色卡"
                    f"（{sku_count} 个规格，如 {first_spec}）"
                ),
                "headline": f"{audience}的{product.category}首选｜{product.name} {price_text}",
                "selling_point": f"多规格覆盖（{sku_count} 个 SKU）",
                "visual_suggestion": (
                    "自然光实拍 + 轻微补光，色卡标注可选规格，底部留白放促销利益点；"
                    "同一模特连续三帧不同场景，形成系列感。"
                ),
            },
        },
    ]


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


def generate_review_report(
    product: Product,
    metric: MetricRecord,
    diagnosis: Diagnosis | None,
    confirmed_plans: list[CreativePlan],
    approved_assets: list[Asset],
    ad_plans: list[AdPlan],
) -> dict:
    """生成 SPEC 6.4 五段经营复盘报告。

    数据只来自当前商品：最新周期 MetricRecord + 最新诊断 + 已确认创意方案 +
    已审核通过且未归档素材 + 已审批投放建议。MOCK 模板拼装。
    """
    time.sleep(random.uniform(*MOCK_DELAY_RANGE))

    gmv = float(metric.gmv)
    impressions = metric.impressions
    clicks = metric.clicks
    conversions = metric.conversions
    ctr = float(metric.ctr)
    cvr = float(metric.cvr)
    roi = float(metric.roi)
    target_gmv = float(metric.target_gmv)
    target_ctr = float(metric.target_ctr)
    target_cvr = float(metric.target_cvr)

    points = _selling_points_of(diagnosis) if diagnosis is not None else []
    if not points:
        points = _split_note(product.main_sku_note) or [product.name]
    main_point = points[0]
    blockers = []
    if diagnosis is not None:
        blockers = [str(item).strip() for item in (diagnosis.conversion_blockers or []) if item]
    blocker = blockers[0] if blockers else "详情页缺少可视化证据"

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

    ctr_note = (
        f"CTR {_fmt_pct(ctr)} 高于目标 {_fmt_pct(target_ctr)}"
        if target_ctr > 0 and ctr >= target_ctr
        else f"CTR {_fmt_pct(ctr)} 未达目标 {_fmt_pct(target_ctr)}"
    )
    cvr_note = (
        f"CVR {_fmt_pct(cvr)} 已达目标 {_fmt_pct(target_cvr)}，详情页承接有效"
        if target_cvr > 0 and cvr >= target_cvr
        else f"CVR {_fmt_pct(cvr)} 低于目标 {_fmt_pct(target_cvr)}，详情页承接不足（卡点：{blocker[:36]}）"
    )
    if target_gmv > 0:
        gmv_diff = (gmv - target_gmv) / target_gmv * 100
        gmv_note = f"周期 {metric.period_note} GMV {_fmt_money(gmv)}，目标 {_fmt_money(target_gmv)}，偏差 {gmv_diff:+.1f}%"
    else:
        gmv_diff = 0.0
        gmv_note = f"周期 {metric.period_note} GMV {_fmt_money(gmv)}（未设置目标）"

    attribution = (
        f"{gmv_note}。{ctr_note}；{cvr_note}。"
        f"曝光 {impressions} / 点击 {clicks} / 转化 {conversions}，ROI {roi:.2f}。"
        f"结合诊断结论「{main_point}」与优化方向，本轮波动主要来自转化承接而非流量规模。"
    )

    action_items = []
    if target_cvr > 0 and cvr < target_cvr:
        action_items.append(
            f"详情页承接优化：补充「{main_point}」的面料特写与上身实拍证据，"
            f"优先解决卡点：{blocker[:40]}。"
        )
    if target_ctr > 0 and ctr >= target_ctr:
        action_items.append(
            f"素材扩量：CTR {_fmt_pct(ctr)} 已达标，对同方向素材组预算上浮 20%，"
            f"并以小预算测试第二组主图。"
        )
    if target_gmv > 0 and gmv < target_gmv:
        action_items.append(
            f"目标补差：GMV 距目标差 {abs(gmv_diff):.1f}%，下一轮优先提升转化率，"
            f"暂不盲目加大曝光。"
        )
    action_items.append(
        f"将本轮结论（周期：{metric.period_note}）转入下一轮诊断，"
        f"重点复核「{main_point}」卖点证据是否足够。"
    )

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
            "approved_assets": [
                {"asset_id": asset.id, "url": asset.url, "tags": list(asset.tags or [])}
                for asset in approved_assets
            ],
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
                for plan in ad_plans
            ],
        },
        "performance_review": {
            "period_note": metric.period_note,
            "metrics": {
                "gmv": gmv,
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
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
            "attribution": attribution,
            "action_items": action_items,
        },
    }


def generate_ad_plan(
    product: Product,
    diagnosis: Diagnosis | None,
    approved_assets: list[Asset],
) -> dict:
    """生成投放建议（人群 / 出价 / 预算 / 素材组合）。

    红线：只产出运营决策参考文本，不调用任何外部广告平台接口、不做扣费。
    素材组合只允许来自 review_status=approved 的素材（由调用方保证）。
    """
    # MOCK：模板 + 商品/诊断/已审核素材字段拼装
    time.sleep(random.uniform(*MOCK_DELAY_RANGE))

    price = float(product.price)
    points = (
        _selling_points_of(diagnosis)
        if diagnosis is not None
        else _split_note(product.main_sku_note) or [product.name]
    )
    main_point = points[0]
    audience_brief = (
        _audience_brief(diagnosis) if diagnosis is not None else f"{product.category}目标客群"
    )
    price_band = ""
    blockers: list[str] = []
    if diagnosis is not None:
        price_band = (diagnosis.price_band_analysis or "").split("。")[0]
        blockers = [str(item).strip() for item in (diagnosis.conversion_blockers or []) if item]
    blocker = blockers[0] if blockers else "详情页缺少可视化证据"

    audience = (
        f"定向：{audience_brief}；兴趣标签：{product.category}、{main_point}；"
        f"行为定向：近 30 天搜索/收藏同类目未下单人群；"
        f"排除：近 7 天已购、低活跃人群。核心说服点围绕「{main_point}」，"
        f"对应卡点「{blocker[:30]}」用素材证据化解。"
    )

    bid_strategy = (
        f"小预算测试：优先 OCPM 成交出价，初始出价 {price * 0.08:.2f} 元（约客单价 8%）；"
        f"CTR ≥ 2% 的素材组出价上浮 10%，连续 2 天 ROI < 1.2 的素材组关停。"
        + (f"价格参考：{price_band}" if price_band else "")
    )

    total_budget = price * 4
    budget_note = (
        f"7 天测试期，总预算 {total_budget:.0f} 元（约 4 件客单价），日预算 {total_budget / 7:.0f} 元；"
        f"目标 GMV {price * 8:.0f} 元、ROI ≥ 2.0；单素材组消耗超过日预算 40% 且无转化即暂停。"
    )
    if not approved_assets:
        budget_note += (
            "当前无可用素材（已审核通过且未归档），建议先完成素材审核或取消归档后再投放。"
        )

    material_combo: list[dict] = []
    for asset in approved_assets[:3]:
        task_type = asset.task.type if asset.task else "image"
        if task_type == "video_script":
            role = "视频素材"
        else:
            role = "主图" if not any(item["role"] == "主图" for item in material_combo) else "辅图"
        material_combo.append({"asset_id": asset.id, "url": asset.url, "role": role})

    return {
        "audience": audience,
        "bid_strategy": bid_strategy,
        "budget_note": budget_note,
        "material_combo": material_combo,
    }


def generate_video_scripts(product: Product, diagnosis: Diagnosis) -> list[dict]:
    """生成 ≥3 套差异化短视频脚本（SPEC 6.3）。"""
    # MOCK：模板 + 商品/诊断字段拼装，二期替换为真实模型调用
    time.sleep(random.uniform(*MOCK_DELAY_RANGE))
    ctx = _context_of(product, diagnosis)
    price_text = _money(ctx["price"])
    price_line = ctx["price_band"] or f"本品售价 {price_text}，价格带待复核。"
    main_point = ctx["main_point"]
    second_point = ctx["second_point"]
    audience = ctx["audience"]
    blocker = ctx["blocker"]
    sku_count = ctx["sku_count"]

    return [
        {
            "title": "视频脚本 A｜痛点开场型（3 秒抓人）",
            "content": {
                "hook": f"前 3 秒：镜头怼近汗湿后背 + 字幕「{blocker[:24]}」",
                "shots": [
                    {
                        "scene": "特写：闷热环境里衣物贴身、后背汗渍",
                        "line": "夏天穿防晒衣，最怕又闷又黏。",
                    },
                    {
                        "scene": f"手持 {product.name} 面料，对光拉伸展示透气纹理",
                        "line": f"这件用的是{main_point}，透气和防晒一起解决。",
                    },
                    {
                        "scene": "户外出街中景 + 参数特写叠加",
                        "line": price_line,
                    },
                    {
                        "scene": "左右分屏：竞品与本品同时吹风，面料起伏对比",
                        "line": "同价位放一起对比，差距一眼能看出来。",
                    },
                ],
                "cta": f"现在下单 {product.name}，{price_text} 到手，先试一件看体感。",
            },
        },
        {
            "title": "视频脚本 B｜测评实验型（可信度优先）",
            "content": {
                "hook": "前 3 秒：两张面料同时做透气实验，字幕「贵的这几十块差在哪？」",
                "shots": [
                    {
                        "scene": "实验台：两张面料覆盖热水杯，玻璃罩起雾对比",
                        "line": "先做透气测试，看谁先起雾。",
                    },
                    {
                        "scene": f"面料特写 + 参数标注（{main_point}）",
                        "line": f"本品主打{main_point}，参数直接摆出来。",
                    },
                    {
                        "scene": f"{audience}真人上身，连续走动 30 秒",
                        "line": "真人上身走一圈，看贴不贴身、闷不闷。",
                    },
                    {
                        "scene": "对比结论字幕板 + 价格对照",
                        "line": price_line,
                    },
                ],
                "cta": f"想要{main_point}又要价格合适的，直接冲 {product.name}，{price_text} 先到先得。",
            },
        },
        {
            "title": "视频脚本 C｜场景种草型（冲转化）",
            "content": {
                "hook": f"前 3 秒：{audience}通勤出门，字幕「通勤 10 小时，后背还是干的」",
                "shots": [
                    {
                        "scene": "清晨通勤：地铁口、阳光直射，模特抬手挡光",
                        "line": "每天通勤两小时，防晒衣必须轻薄透气。",
                    },
                    {
                        "scene": f"办公场景：脱下外套搭在椅背，展示{second_point}",
                        "line": f"这件 {product.name}，{second_point}做得很实在。",
                    },
                    {
                        "scene": "傍晚户外：逆光走动，衣摆飘动 + 规格色卡快切",
                        "line": f"{sku_count} 个规格可选，通勤和户外都能穿。",
                    },
                ],
                "cta": f"链接在下方，{price_text} 入手，不合适随时退。",
            },
        },
    ]
