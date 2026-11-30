"""AI 内容生成服务（一期全部 Mock）。

MOCK：本模块用模板 + 当前商品/竞品的真实字段拼装结构化假数据，不接任何真实大模型，
不要求 API Key。二期只需把 generate_* 内部替换为真实 LLM 调用，返回结构保持不变，
前端与表结构都不用改。
"""

from __future__ import annotations

import random
import time

from app.models import Competitor, Product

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
