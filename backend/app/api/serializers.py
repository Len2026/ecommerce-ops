"""常用查询辅助：把 ORM 对象转成响应模型，统一计算派生字段。"""

from __future__ import annotations

from app.models import (
    AdPlan,
    Asset,
    AssetTask,
    CreativePlan,
    Diagnosis,
    MetricRecord,
    Product,
    ReviewReport,
    Shop,
    SKU,
    SkuPlatformMapping,
    StockMovement,
)
from app.schemas import (
    AdPlanOut,
    AssetOut,
    AssetTaskOut,
    CreativePlanOut,
    DiagnosisOut,
    MetricRecordOut,
    PlatformMappingOut,
    ProductDetailOut,
    ProductOut,
    ReviewReportOut,
    SKUOut,
    ShopOut,
    StockMovementOut,
)


def shop_out(shop: Shop, product_count: int = 0) -> ShopOut:
    return ShopOut(
        id=shop.id,
        name=shop.name,
        platform=shop.platform,
        product_count=product_count,
        created_at=shop.created_at,
    )


def platform_mapping_out(mapping: SkuPlatformMapping) -> PlatformMappingOut:
    return PlatformMappingOut(
        id=mapping.id,
        sku_id=mapping.sku_id,
        platform=mapping.platform,
        platform_spec_name=mapping.platform_spec_name,
        created_at=mapping.created_at,
    )


def stock_movement_out(movement: StockMovement) -> StockMovementOut:
    return StockMovementOut(
        id=movement.id,
        sku_id=movement.sku_id,
        delta=movement.delta,
        stock_before=movement.stock_before,
        stock_after=movement.stock_after,
        reason=movement.reason,
        operator=movement.operator,
        created_at=movement.created_at,
    )


def sku_out(sku: SKU) -> SKUOut:
    return SKUOut(
        id=sku.id,
        product_id=sku.product_id,
        spec_name=sku.spec_name,
        stock=sku.stock,
        stock_threshold=sku.stock_threshold,
        price=float(sku.price),
        is_low_stock=sku.stock < sku.stock_threshold,
        platform_mappings=[platform_mapping_out(item) for item in sku.platform_mappings],
    )


def product_out(product: Product) -> ProductOut:
    return ProductOut(
        id=product.id,
        shop_id=product.shop_id,
        shop_name=product.shop.name if product.shop else None,
        name=product.name,
        category=product.category,
        price=float(product.price),
        main_sku_note=product.main_sku_note,
        status=product.status,
        created_at=product.created_at,
    )


def diagnosis_out(diagnosis: Diagnosis) -> DiagnosisOut:
    return DiagnosisOut(
        id=diagnosis.id,
        product_id=diagnosis.product_id,
        audience=diagnosis.audience or "",
        price_band_analysis=diagnosis.price_band_analysis or "",
        selling_point_matrix=diagnosis.selling_point_matrix or [],
        conversion_blockers=diagnosis.conversion_blockers or [],
        optimization_directions=diagnosis.optimization_directions or [],
        source_action_items=diagnosis.source_action_items,
        status=diagnosis.status,
        created_at=diagnosis.created_at,
        updated_at=diagnosis.updated_at,
    )


def creative_plan_out(plan: CreativePlan) -> CreativePlanOut:
    return CreativePlanOut(
        id=plan.id,
        product_id=plan.product_id,
        diagnosis_id=plan.diagnosis_id,
        type=plan.type,
        title=plan.title or "",
        content=plan.content or {},
        status=plan.status,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


def asset_task_out(task: AssetTask) -> AssetTaskOut:
    return AssetTaskOut(
        id=task.id,
        product_id=task.product_id,
        plan_id=task.plan_id,
        type=task.type,
        status=task.status,
        progress=task.progress,
        result_url=task.result_url,
        error=task.error,
        retry_count=task.retry_count,
        provider_task_id=task.provider_task_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def asset_out(asset: Asset) -> AssetOut:
    return AssetOut(
        id=asset.id,
        product_id=asset.product_id,
        task_id=asset.task_id,
        url=asset.url,
        tags=list(asset.tags or []),
        review_status=asset.review_status,
        is_archived=asset.is_archived,
        created_at=asset.created_at,
    )


def ad_plan_out(plan: AdPlan) -> AdPlanOut:
    return AdPlanOut(
        id=plan.id,
        product_id=plan.product_id,
        audience=plan.audience or "",
        bid_strategy=plan.bid_strategy or "",
        budget_note=plan.budget_note or "",
        material_combo=list(plan.material_combo or []),
        decision=plan.decision,
        reviewer=plan.reviewer,
        reviewed_at=plan.reviewed_at,
        remark=plan.remark,
        created_at=plan.created_at,
    )


def metric_record_out(record: MetricRecord) -> MetricRecordOut:
    return MetricRecordOut(
        id=record.id,
        product_id=record.product_id,
        period_note=record.period_note,
        gmv=float(record.gmv),
        impressions=record.impressions,
        clicks=record.clicks,
        conversions=record.conversions,
        ctr=float(record.ctr),
        cvr=float(record.cvr),
        roi=float(record.roi),
        target_gmv=float(record.target_gmv),
        target_ctr=float(record.target_ctr),
        target_cvr=float(record.target_cvr),
        created_at=record.created_at,
    )


def review_report_out(report: ReviewReport) -> ReviewReportOut:
    return ReviewReportOut(
        id=report.id,
        product_id=report.product_id,
        content=report.content or {},
        created_at=report.created_at,
    )


def product_detail_out(product: Product) -> ProductDetailOut:
    base = product_out(product)
    return ProductDetailOut(
        **base.model_dump(),
        skus=[sku_out(sku) for sku in sorted(product.skus, key=lambda s: s.id)],
        competitors=[
            {
                "id": c.id,
                "product_id": c.product_id,
                "name": c.name,
                "price": float(c.price),
                "selling_points": c.selling_points,
                "notes": c.notes,
            }
            for c in sorted(product.competitors, key=lambda c: c.id)
        ],
    )
