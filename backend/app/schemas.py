"""接口出入参模型（M1：店铺 / 商品 / SKU / 竞品 / 大盘）。"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProductStatus = Literal["on_sale", "paused"]


# ---------- 通用 ----------
class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    database: str
    env: str


class OkOut(BaseModel):
    ok: bool = True


# ---------- 店铺 ----------
class ShopCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    platform: str = Field(default="其他", min_length=1, max_length=32)


class ShopUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    platform: str | None = Field(default=None, min_length=1, max_length=32)


class ShopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    platform: str
    product_count: int = 0
    created_at: datetime


# ---------- SKU ----------
class SKUCreate(BaseModel):
    spec_name: str = Field(min_length=1, max_length=128)
    stock: int = Field(default=0, ge=0)
    stock_threshold: int = Field(default=10, ge=0)
    price: float = Field(default=0, ge=0)


class SKUUpdate(BaseModel):
    spec_name: str | None = Field(default=None, min_length=1, max_length=128)
    stock: int | None = Field(default=None, ge=0)
    stock_threshold: int | None = Field(default=None, ge=0)
    price: float | None = Field(default=None, ge=0)


class SKUOut(BaseModel):
    id: int
    product_id: int
    spec_name: str
    stock: int
    stock_threshold: int
    price: float
    is_low_stock: bool = False
    platform_mappings: list["PlatformMappingOut"] = []


# ---------- 库存流水与平台映射 ----------
class StockMovementOut(BaseModel):
    id: int
    sku_id: int
    delta: int
    stock_before: int
    stock_after: int
    reason: str
    operator: str
    created_at: datetime


class PlatformMappingCreate(BaseModel):
    platform: str = Field(min_length=1, max_length=32)
    platform_spec_name: str = Field(min_length=1, max_length=128)


class PlatformMappingOut(BaseModel):
    id: int
    sku_id: int
    platform: str
    platform_spec_name: str
    created_at: datetime


# ---------- 竞品 ----------
class CompetitorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    price: float = Field(default=0, ge=0)
    selling_points: str | None = None
    notes: str | None = None


class CompetitorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    price: float | None = Field(default=None, ge=0)
    selling_points: str | None = None
    notes: str | None = None


class CompetitorOut(BaseModel):
    id: int
    product_id: int
    name: str
    price: float
    selling_points: str | None = None
    notes: str | None = None


# ---------- 商品 ----------
class ProductCreate(BaseModel):
    shop_id: int
    name: str = Field(min_length=1, max_length=128)
    category: str = Field(default="未分类", max_length=64)
    price: float = Field(default=0, ge=0)
    main_sku_note: str | None = Field(default=None, max_length=255)
    status: ProductStatus = "on_sale"


class ProductUpdate(BaseModel):
    shop_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=128)
    category: str | None = Field(default=None, max_length=64)
    price: float | None = Field(default=None, ge=0)
    main_sku_note: str | None = Field(default=None, max_length=255)
    status: ProductStatus | None = None


class ProductOut(BaseModel):
    id: int
    shop_id: int
    shop_name: str | None = None
    name: str
    category: str
    price: float
    main_sku_note: str | None = None
    status: str
    created_at: datetime


class ProductDetailOut(ProductOut):
    skus: list[SKUOut] = []
    competitors: list[CompetitorOut] = []


# ---------- 商品诊断 ----------
class SellingPointItem(BaseModel):
    """卖点矩阵单行：卖点 / 证据 / 与竞品差异。"""

    selling_point: str = ""
    evidence: str = ""
    vs_competitor: str = ""


class DiagnosisOut(BaseModel):
    id: int
    product_id: int
    audience: str
    price_band_analysis: str
    selling_point_matrix: list[SellingPointItem]
    conversion_blockers: list[str]
    optimization_directions: list[str]
    source_action_items: list[str] | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class DiagnosisUpdate(BaseModel):
    audience: str | None = None
    price_band_analysis: str | None = None
    selling_point_matrix: list[SellingPointItem] | None = None
    conversion_blockers: list[str] | None = None
    optimization_directions: list[str] | None = None


# ---------- 创意方案 ----------
CreativePlanType = Literal["image", "video_script"]


class ImagePlanContent(BaseModel):
    """SPEC 6.2：构图版式 / 核心文案 / 主打卖点 / 视觉呈现建议。字段必填且非空。"""

    layout: str = Field(min_length=1)
    headline: str = Field(min_length=1)
    selling_point: str = Field(min_length=1)
    visual_suggestion: str = Field(min_length=1)


class VideoShot(BaseModel):
    """分镜：画面描述 + 口播台词。字段必填且非空。"""

    scene: str = Field(min_length=1)
    line: str = Field(min_length=1)


class VideoScriptContent(BaseModel):
    """SPEC 6.3：开头 3 秒钩子 / 分镜列表 / 促单转化话术。字段必填且非空。"""

    hook: str = Field(min_length=1)
    shots: list[VideoShot]
    cta: str = Field(min_length=1)


class CreativePlanGenerate(BaseModel):
    type: CreativePlanType


class CreativePlanOut(BaseModel):
    id: int
    product_id: int
    diagnosis_id: int | None = None
    type: str
    title: str
    content: dict
    status: str
    created_at: datetime
    updated_at: datetime


class CreativePlanUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=128)
    content: dict | None = None


# ---------- 素材任务与素材 ----------
AssetTaskType = Literal["image", "video_script"]
AssetTaskStatus = Literal["pending", "running", "succeeded", "failed", "timeout", "cancelled"]
ReviewStatus = Literal["pending", "approved", "rejected"]


class AssetTaskCreate(BaseModel):
    type: AssetTaskType
    plan_id: int | None = None
    # 演示开关：Mock 失败 / Mock 超时（重试时自动清除）
    force_fail: bool = False
    force_timeout: bool = False


class AssetTaskOut(BaseModel):
    id: int
    product_id: int
    plan_id: int | None = None
    type: str
    status: str
    progress: int
    result_url: str | None = None
    error: str | None = None
    retry_count: int
    provider_task_id: str | None = None
    created_at: datetime
    updated_at: datetime


class AssetUpdate(BaseModel):
    tags: list[str] | None = None
    review_status: ReviewStatus | None = None
    is_archived: bool | None = None


class AssetOut(BaseModel):
    id: int
    product_id: int
    task_id: int
    url: str
    tags: list[str]
    review_status: str
    is_archived: bool
    created_at: datetime


# ---------- 投放建议 ----------
class MaterialComboItem(BaseModel):
    """素材组合项：只允许引用该商品 review_status=approved 的素材。"""

    asset_id: int
    url: str
    role: str


class AdPlanOut(BaseModel):
    id: int
    product_id: int
    audience: str
    bid_strategy: str
    budget_note: str
    material_combo: list[MaterialComboItem]
    decision: str
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    remark: str | None = None
    created_at: datetime


class AdPlanDecision(BaseModel):
    """审批人由服务端从当前登录用户写入，请求体不再接受 reviewer。"""

    decision: Literal["approved", "rejected"]
    remark: str | None = None


# ---------- 经营数据 ----------
class MetricRecordCreate(BaseModel):
    """一条记录 = 一个周期汇总；ctr / cvr 由后端计算，roi 为回填项。"""

    period_note: str = Field(min_length=1, max_length=64)
    gmv: float = Field(default=0, ge=0)
    impressions: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    conversions: int = Field(default=0, ge=0)
    roi: float = Field(default=0, ge=0)
    target_gmv: float = Field(default=0, ge=0)
    target_ctr: float = Field(default=0, ge=0)
    target_cvr: float = Field(default=0, ge=0)


class MetricRecordUpdate(BaseModel):
    period_note: str | None = Field(default=None, min_length=1, max_length=64)
    gmv: float | None = Field(default=None, ge=0)
    impressions: int | None = Field(default=None, ge=0)
    clicks: int | None = Field(default=None, ge=0)
    conversions: int | None = Field(default=None, ge=0)
    roi: float | None = Field(default=None, ge=0)
    target_gmv: float | None = Field(default=None, ge=0)
    target_ctr: float | None = Field(default=None, ge=0)
    target_cvr: float | None = Field(default=None, ge=0)


class MetricRecordOut(BaseModel):
    id: int
    product_id: int
    period_note: str
    gmv: float
    impressions: int
    clicks: int
    conversions: int
    ctr: float
    cvr: float
    roi: float
    target_gmv: float
    target_ctr: float
    target_cvr: float
    created_at: datetime


# ---------- 复盘报告 ----------
class ReviewReportOut(BaseModel):
    id: int
    product_id: int
    content: dict
    created_at: datetime


# ---------- 登录 ----------
class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- 系统配置 ----------
class ProviderSettings(BaseModel):
    name: str = Field(default="", max_length=64)
    base_url: str = Field(default="", max_length=255)
    model: str = Field(default="", max_length=128)
    timeout: int = Field(default=30, ge=0, le=3600)
    retry: int = Field(default=2, ge=0, le=10)


class QueueSettings(BaseModel):
    concurrency: int = Field(default=2, ge=1, le=16)
    timeout_seconds: int = Field(default=60, ge=1, le=3600)
    max_retry: int = Field(default=3, ge=0, le=10)


class SettingsPayload(BaseModel):
    llm: ProviderSettings
    image: ProviderSettings
    video: ProviderSettings
    queue: QueueSettings


class SettingsOut(SettingsPayload):
    pass


class PlatformCredentialIn(BaseModel):
    """只接受接入标识与状态，不接受任何密码 / Cookie 字段。"""

    shop_id: int
    auth_label: str = Field(min_length=1, max_length=64)
    masked_status: Literal["未接入", "已接入（脱敏）"] = "未接入"


class PlatformCredentialOut(BaseModel):
    id: int
    shop_id: int
    shop_name: str
    platform: str
    auth_label_masked: str
    masked_status: str
    created_at: datetime


# ---------- 批量导入 ----------
ImportType = Literal["product", "sku", "metric"]


class ImportRowOut(BaseModel):
    row: int
    valid: bool
    errors: list[str]
    values: dict[str, str]


class ImportPreviewOut(BaseModel):
    type: str
    total: int
    valid_count: int
    error_count: int
    rows: list[ImportRowOut]


class ImportErrorRow(BaseModel):
    row: int
    reasons: list[str]


class ImportCommitOut(BaseModel):
    created: int
    skipped: int
    errors: list[ImportErrorRow]


# ---------- 大盘 ----------
class MetricTrendPoint(BaseModel):
    id: int
    product_id: int
    product_name: str
    period_note: str
    gmv: float
    ctr: float
    cvr: float
    created_at: datetime
class OverviewOut(BaseModel):
    shop_total: int
    product_total: int
    on_sale_count: int
    stock_alert_count: int


class StockAlertOut(BaseModel):
    sku_id: int
    product_id: int
    product_name: str
    shop_name: str | None = None
    spec_name: str
    stock: int
    stock_threshold: int
