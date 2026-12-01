"""AI 生成结果的结构契约（只用于校验，不参与 API 出参）。

字段名与一期落库结构保持一致：
- 诊断：audience / price_band_analysis / selling_point_matrix / conversion_blockers / optimization_directions
- 创意：title + content（复用 schemas 里的 ImagePlanContent / VideoScriptContent）
- 投放：audience / bid_strategy / budget_note / material_combo
- 复盘：与 context.review_skeleton 完全同构的五段
"""

from __future__ import annotations

from pydantic import BaseModel, Field, RootModel, model_validator

from app.schemas import ImagePlanContent, VideoScriptContent


class DiagnosisSellingPoint(BaseModel):
    selling_point: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    vs_competitor: str = Field(min_length=1)


class DiagnosisContent(BaseModel):
    audience: str = Field(min_length=1)
    price_band_analysis: str = Field(min_length=1)
    selling_point_matrix: list[DiagnosisSellingPoint] = Field(min_length=3)
    conversion_blockers: list[str] = Field(min_length=2)
    optimization_directions: list[str] = Field(min_length=3)

    @model_validator(mode="after")
    def _check_text(self) -> "DiagnosisContent":
        for name, items in (
            ("conversion_blockers", self.conversion_blockers),
            ("optimization_directions", self.optimization_directions),
        ):
            if any(not str(item).strip() for item in items):
                raise ValueError(f"{name} 中不能有空字符串")
        return self


class ImagePlanItem(BaseModel):
    title: str = Field(min_length=1)
    content: ImagePlanContent


class ImagePlanBatch(RootModel[list[ImagePlanItem]]):
    @model_validator(mode="after")
    def _check_batch(self) -> "ImagePlanBatch":
        if len(self.root) < 3:
            raise ValueError("主图方案必须至少 3 组")
        layouts = [item.content.layout.strip() for item in self.root]
        if len(set(layouts)) < len(layouts):
            raise ValueError("每组主图方案的构图版式必须互不相同")
        titles = [item.title.strip() for item in self.root]
        if len(set(titles)) < len(titles):
            raise ValueError("每组主图方案的标题必须互不相同")
        return self


class VideoScriptItem(BaseModel):
    title: str = Field(min_length=1)
    content: VideoScriptContent


class VideoScriptBatch(RootModel[list[VideoScriptItem]]):
    @model_validator(mode="after")
    def _check_batch(self) -> "VideoScriptBatch":
        if len(self.root) < 3:
            raise ValueError("短视频脚本必须至少 3 套")
        for item in self.root:
            if len(item.content.shots) < 3:
                raise ValueError(f"脚本「{item.title}」至少需要 3 条分镜")
        titles = [item.title.strip() for item in self.root]
        if len(set(titles)) < len(titles):
            raise ValueError("每套短视频脚本的标题必须互不相同")
        return self


class AdMaterialChoice(BaseModel):
    asset_id: int = Field(ge=1)
    role: str = Field(min_length=1)


class AdPlanContent(BaseModel):
    audience: str = Field(min_length=1)
    bid_strategy: str = Field(min_length=1)
    budget_note: str = Field(min_length=1)
    material_combo: list[AdMaterialChoice] = Field(default_factory=list)


class ReviewNarrative(BaseModel):
    """复盘只让模型写这两块，其余数值与清单一律以服务端骨架为准。"""

    attribution: str = Field(min_length=1)
    action_items: list[str] = Field(min_length=2)

    @model_validator(mode="after")
    def _check_items(self) -> "ReviewNarrative":
        if any(not str(item).strip() for item in self.action_items):
            raise ValueError("action_items 中不能有空字符串")
        return self


# ---------- 复盘报告最终结构（与一期五段完全同构） ----------
class ReviewOverview(BaseModel):
    product_name: str
    category: str
    price: str
    main_sku: str
    competitor_summary: str


class ReviewDiagnosisSummary(BaseModel):
    diagnosis_id: int | None
    audience: str
    selling_points: list[str]
    blockers: list[str]
    price_competitiveness: str


class PlanRef(BaseModel):
    id: int
    title: str


class AssetRef(BaseModel):
    asset_id: int
    url: str
    tags: list[str]


class ReviewAssetsSummary(BaseModel):
    image_plans: list[PlanRef]
    video_scripts: list[PlanRef]
    approved_assets: list[AssetRef]
    note: str


class ReviewAdRecord(BaseModel):
    id: int
    decision: str
    reviewer: str | None = None
    reviewed_at: str | None = None
    remark: str | None = None
    budget_note: str


class ReviewAdExperiment(BaseModel):
    approved_count: int
    rejected_count: int
    records: list[ReviewAdRecord]


class ReviewComparisonRow(BaseModel):
    metric: str
    target: str
    actual: str
    diff: str
    status: str


class ReviewMetrics(BaseModel):
    gmv: float
    impressions: int
    clicks: int
    conversions: int
    ctr: float
    cvr: float
    roi: float


class ReviewTargets(BaseModel):
    target_gmv: float
    target_ctr: float
    target_cvr: float


class ReviewPerformance(BaseModel):
    period_note: str
    metrics: ReviewMetrics
    targets: ReviewTargets
    comparison: list[ReviewComparisonRow]
    attribution: str
    action_items: list[str]


class ReviewReportContent(BaseModel):
    generated_at: str
    overview: ReviewOverview
    diagnosis_summary: ReviewDiagnosisSummary
    assets_summary: ReviewAssetsSummary
    ad_experiment: ReviewAdExperiment
    performance_review: ReviewPerformance
