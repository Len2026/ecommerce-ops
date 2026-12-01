"""四类 AI 场景的 prompt 模板。

约定：
- system 固定三条硬约束（只输出 JSON / 字段名严格 / 数值不虚构）；
- user 注入服务端整理的上下文 + 目标 JSON schema；
- 投放场景额外约束素材只能从给定 asset_id 清单里选。
"""

from __future__ import annotations

import json

SYSTEM_BASE = (
    "你是资深电商运营专家。严格遵守：\n"
    "1) 只输出一个 JSON 对象或 JSON 数组，不要输出解释、Markdown、代码块围栏；\n"
    "2) 字段名与结构必须与给定 schema 完全一致，不得增删字段或改名；\n"
    "3) 所有数值只能引用输入数据，不得虚构竞品参数、销量、检测报告或平台政策；\n"
    "4) 输出中文内容，避免“最低价/第一/绝对”等绝对化违规词。"
)

DIAGNOSIS_SCHEMA = """{
  "audience": "目标客群，含人群+场景+比价动机，引用售价与竞品",
  "price_band_analysis": "价格带分析，必须写明 高于/低于/持平 竞品均价及百分比",
  "selling_point_matrix": [
    {"selling_point": "卖点", "evidence": "证据（来自商品/SKU/竞品字段）", "vs_competitor": "与竞品的差异"}
  ],
  "conversion_blockers": ["转化卡点"],
  "optimization_directions": ["优化方向"]
}"""

IMAGE_PLAN_SCHEMA = """[
  {"title": "方案标题", "content": {
    "layout": "构图版式",
    "headline": "核心文案",
    "selling_point": "主打卖点",
    "visual_suggestion": "视觉呈现建议"
  }}
]"""

VIDEO_SCRIPT_SCHEMA = """[
  {"title": "脚本标题", "content": {
    "hook": "开头 3 秒钩子（画面+字幕）",
    "shots": [{"scene": "画面描述（景别/动作/字幕）", "line": "口播台词"}],
    "cta": "促单转化话术"
  }}
]"""

AD_PLAN_SCHEMA = """{
  "audience": "人群定向",
  "bid_strategy": "出价策略（含出价方式与调整规则）",
  "budget_note": "预算说明",
  "material_combo": [{"asset_id": 1, "role": "主图|辅图|视频素材"}]
}"""

REVIEW_NARRATIVE_SCHEMA = """{
  "attribution": "归因总结（2~4 句，必须引用给定的 CTR/CVR/GMV 与目标差距）",
  "action_items": ["可执行行动项"]
}"""


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def diagnosis_messages(ctx: dict) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_BASE + "\n场景：商品诊断。"},
        {
            "role": "user",
            "content": (
                "## 商品\n"
                f"{_json(ctx['product'])}\n\n"
                "## 竞品（可能为空数组）\n"
                f"{_json(ctx['competitors'])}\n\n"
                "## 输出 JSON（严格）\n"
                f"{DIAGNOSIS_SCHEMA}\n\n"
                "## 要求\n"
                "- selling_point_matrix 输出 3~5 行，三字段都不得为空；\n"
                "- conversion_blockers 至少 2 条，optimization_directions 至少 3 条；\n"
                "- 竞品为空时明确写“待补录竞品复核”，不得编造竞品；\n"
                "- 价格带必须给出方向词（高于/低于/持平）与百分比。"
            ),
        },
    ]


def image_plan_messages(ctx: dict) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_BASE + "\n场景：电商主图方案策划。"},
        {
            "role": "user",
            "content": (
                "## 商品\n"
                f"{_json(ctx['product'])}\n\n"
                "## 最新诊断\n"
                f"{_json(ctx['diagnosis'])}\n\n"
                "## 输出 JSON 数组（恰好 3 组）\n"
                f"{IMAGE_PLAN_SCHEMA}\n\n"
                "## 要求\n"
                "- 3 组方向必须不同：痛点对比式 / 卖点信息图式 / 场景+规格展示式；\n"
                "- 每组 4 个字段都不得为空，构图版式必须可实际拍摄；\n"
                "- headline 要含商品名或核心卖点，禁止空洞形容词堆砌。"
            ),
        },
    ]


def video_script_messages(ctx: dict) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_BASE + "\n场景：短视频带货脚本编导。"},
        {
            "role": "user",
            "content": (
                "## 商品\n"
                f"{_json(ctx['product'])}\n\n"
                "## 最新诊断\n"
                f"{_json(ctx['diagnosis'])}\n\n"
                "## 输出 JSON 数组（恰好 3 套）\n"
                f"{VIDEO_SCRIPT_SCHEMA}\n\n"
                "## 要求\n"
                "- 3 套风格不同：痛点开场 / 测评实验 / 场景种草；\n"
                "- 每套 shots 输出 3~5 条，scene 写镜头语言，line 是可念的口语；\n"
                "- cta 必须包含价格或明确利益点。"
            ),
        },
    ]


def ad_plan_messages(ctx: dict) -> list[dict]:
    return [
        {
            "role": "system",
            "content": SYSTEM_BASE
            + "\n场景：投放建议。只能给建议，禁止输出任何广告平台操作、扣费或自动建计划。",
        },
        {
            "role": "user",
            "content": (
                "## 商品\n"
                f"{_json(ctx['product'])}\n\n"
                "## 最新诊断（可能为 null）\n"
                f"{_json(ctx['diagnosis'])}\n\n"
                "## 已审核通过且未归档的素材（只能从此清单选择 asset_id）\n"
                f"{_json(ctx['assets'])}\n\n"
                "## 输出 JSON（严格）\n"
                f"{AD_PLAN_SCHEMA}\n\n"
                "## 要求\n"
                "- material_combo 最多 3 个，asset_id 必须来自上面的清单，禁止输出 url；\n"
                "- 若素材清单为空，material_combo 必须为空数组，并在 budget_note 说明“无可用素材”；\n"
                "- bid_strategy 必须含出价方式与调整规则，不得承诺 ROI 结果。"
            ),
        },
    ]


def review_narrative_messages(ctx: dict) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_BASE + "\n场景：单品经营复盘分析师。"},
        {
            "role": "user",
            "content": (
                "## 商品\n"
                f"{_json(ctx['product'])}\n\n"
                "## 最新诊断（可能为 null）\n"
                f"{_json(ctx['diagnosis'])}\n\n"
                "## 本期经营数据与目标对比（数值由系统计算，不得改动）\n"
                f"{_json(ctx['performance'])}\n\n"
                "## 已确认创意方案\n"
                f"{_json(ctx['plans'])}\n\n"
                "## 已通过素材\n"
                f"{_json(ctx['assets'])}\n\n"
                "## 已审批投放记录\n"
                f"{_json(ctx['ad_plans'])}\n\n"
                "## 输出 JSON（严格，只写两块）\n"
                f"{REVIEW_NARRATIVE_SCHEMA}\n\n"
                "## 要求\n"
                "- attribution 2~4 句，必须引用给定 CTR/CVR/GMV 与目标的差距；\n"
                "- action_items 输出 2~5 条，必须能落地到素材、详情页或下一轮诊断；\n"
                "- 不得输出新的数字，也不得复述表格内容。"
            ),
        },
    ]
