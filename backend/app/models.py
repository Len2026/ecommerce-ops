"""数据模型：店铺 / 商品 / SKU / 竞品 / 诊断 / 创意方案 / 素材任务 / 素材 / 投放建议 / 经营数据 / 复盘报告 / 系统配置 / 平台授权占位。"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="其他")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    products: Mapped[list["Product"]] = relationship(
        back_populates="shop", cascade="all, delete-orphan", passive_deletes=True
    )


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="未分类")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))
    main_sku_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # on_sale / paused
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="on_sale")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    shop: Mapped["Shop"] = relationship(back_populates="products")
    skus: Mapped[list["SKU"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    competitors: Mapped[list["Competitor"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    diagnoses: Mapped[list["Diagnosis"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    creative_plans: Mapped[list["CreativePlan"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    asset_tasks: Mapped[list["AssetTask"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    assets: Mapped[list["Asset"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    ad_plans: Mapped[list["AdPlan"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    metric_records: Mapped[list["MetricRecord"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )
    review_reports: Mapped[list["ReviewReport"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )


class SKU(Base):
    __tablename__ = "skus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    spec_name: Mapped[str] = mapped_column(String(128), nullable=False)
    stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))

    product: Mapped["Product"] = relationship(back_populates="skus")
    movements: Mapped[list["StockMovement"]] = relationship(
        back_populates="sku", cascade="all, delete-orphan", passive_deletes=True
    )
    platform_mappings: Mapped[list["SkuPlatformMapping"]] = relationship(
        back_populates="sku", cascade="all, delete-orphan", passive_deletes=True
    )


class StockMovement(Base):
    """库存流水：SKU 创建 / 手动改库存 / 导入时在同一事务内写入。

    期初（seed 示例数据）不写流水，理由见 SPEC 第 13 节决策。
    """

    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_id: Mapped[int] = mapped_column(
        ForeignKey("skus.id", ondelete="CASCADE"), nullable=False, index=True
    )
    delta: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_before: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stock_after: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # create / manual / import / adjust
    reason: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    operator: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    sku: Mapped["SKU"] = relationship(back_populates="movements")


class SkuPlatformMapping(Base):
    """SKU 平台规格映射：同一 SKU 同平台唯一，同一平台下外部编码唯一。"""

    __tablename__ = "sku_platform_mappings"
    __table_args__ = (
        UniqueConstraint("sku_id", "platform", name="uq_sku_platform"),
        UniqueConstraint("platform", "platform_spec_name", name="uq_platform_spec_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_id: Mapped[int] = mapped_column(
        ForeignKey("skus.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    platform_spec_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    sku: Mapped["SKU"] = relationship(back_populates="platform_mappings")


class Competitor(Base):
    __tablename__ = "competitors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0"))
    selling_points: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped["Product"] = relationship(back_populates="competitors")


class Diagnosis(Base):
    """商品诊断：五块结构固定存 JSON/Text，所有内容可在线编辑。"""

    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    audience: Mapped[str] = mapped_column(Text, nullable=False, default="")
    price_band_analysis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # [{"selling_point": str, "evidence": str, "vs_competitor": str}]
    selling_point_matrix: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    conversion_blockers: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    optimization_directions: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # M6「行动项转入下一轮诊断」留痕，M2 不写入
    source_action_items: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # draft / confirmed / archived
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="diagnoses")


class CreativePlan(Base):
    """创意方案：一条记录 = 一组主图方案或一套视频脚本，内容全程可编辑。"""

    __tablename__ = "creative_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 生成依据的诊断（留痕用，诊断删除后置空）
    diagnosis_id: Mapped[int | None] = mapped_column(
        ForeignKey("diagnoses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # image / video_script
    type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    content: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # draft / confirmed / archived
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="creative_plans")


class AssetTask(Base):
    """素材生成任务：状态机 pending -> running -> succeeded|failed|timeout|cancelled。"""

    __tablename__ = "asset_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_id: Mapped[int | None] = mapped_column(
        ForeignKey("creative_plans.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # image / video
    type: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending", index=True)
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    result_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # 真实生图服务商任务 id（仅 ASSET_MODE=real 的 image 任务使用）
    provider_task_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # 演示开关：Mock 失败 / Mock 超时，重试时自动清除
    force_fail: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    force_timeout: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="asset_tasks")
    assets: Mapped[list["Asset"]] = relationship(
        back_populates="task", cascade="all, delete-orphan", passive_deletes=True
    )


class Asset(Base):
    """素材：审核状态与归档分离（归档用 is_archived，不覆盖 review_status）。"""

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id: Mapped[int] = mapped_column(
        ForeignKey("asset_tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # pending / approved / rejected
    review_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", index=True
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="assets")
    task: Mapped["AssetTask"] = relationship(back_populates="assets")


class AdPlan(Base):
    """投放建议 + 人工审批记录。

    红线：本表只存运营决策参考与人工审批留痕，
    禁止在本项目内调用任何外部广告平台接口、禁止自动扣费或自动建计划。
    """

    __tablename__ = "ad_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    audience: Mapped[str] = mapped_column(Text, nullable=False, default="")
    bid_strategy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    budget_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # [{"asset_id": int, "url": str, "role": str}]，只允许引用审核通过的素材
    material_combo: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # pending / approved / rejected
    decision: Mapped[str] = mapped_column(String(16), nullable=False, default="pending", index=True)
    reviewer: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="ad_plans")


class MetricRecord(Base):
    """经营数据：一条记录 = 一个周期汇总（如「近7天」），不按日拆分。

    ctr / cvr 由后端依据 impressions / clicks / conversions 计算后落库，前端只读；
    roi 为回填项（数据模型无投放消耗字段，无法由前四项推导）。
    """

    __tablename__ = "metric_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period_note: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    gmv: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # 百分比数值，例如 2.35 表示 2.35%
    ctr: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=0)
    cvr: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=0)
    roi: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=0)
    target_gmv: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    target_ctr: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=0)
    target_cvr: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="metric_records")


class ReviewReport(Base):
    """经营复盘报告：content 为 SPEC 6.4 五段结构（JSON）。"""

    __tablename__ = "review_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    product: Mapped["Product"] = relationship(back_populates="review_reports")


class User(Base):
    """登录用户：密码只存加盐哈希，任何接口不返回 password_hash。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # operator / admin
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="operator")
    display_name: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class SysConfig(Base):
    """键值配置：模型接口占位参数、任务队列参数（不存任何密钥明文）。"""

    __tablename__ = "sys_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    config_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    config_value: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class PlatformCredential(Base):
    """平台授权占位：只存接入标识与脱敏状态，严禁存明文密码 / Cookie。"""

    __tablename__ = "platform_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(
        ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="其他")
    auth_label: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    masked_status: Mapped[str] = mapped_column(String(32), nullable=False, default="未接入")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
