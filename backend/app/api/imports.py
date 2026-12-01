"""批量导入：商品 / SKU 库存 / 经营数据三类 CSV。

流程：模板下载 -> 上传解析预览（逐行校验、错误行明细）-> 确认后才落库，
错误行跳过并在结果中报告。只支持 UTF-8 编码的 .csv（一期不做 Excel 与字段映射）。
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.metrics import _ctr, _cvr
from app.auth import get_current_user
from app.db import get_db
from app.inventory import record_stock_movement
from app.models import MetricRecord, Product, SKU, Shop, User
from app.schemas import (
    ImportCommitOut,
    ImportErrorRow,
    ImportPreviewOut,
    ImportRowOut,
    ImportType,
)

router = APIRouter(tags=["imports"])

MAX_FILE_BYTES = 5 * 1024 * 1024

TEMPLATES: dict[str, dict] = {
    "product": {
        "filename": "products_template.csv",
        "headers": ["店铺ID", "商品名称", "品类", "售价", "主推SKU说明", "状态"],
    },
    "sku": {
        "filename": "skus_template.csv",
        "headers": ["商品ID", "规格名称", "库存", "库存预警阈值", "售价"],
    },
    "metric": {
        "filename": "metrics_template.csv",
        "headers": [
            "商品ID",
            "周期说明",
            "GMV",
            "曝光",
            "点击",
            "转化",
            "ROI",
            "目标GMV",
            "目标CTR",
            "目标CVR",
        ],
    },
}

STATUS_MAP = {
    "on_sale": "on_sale",
    "在售": "on_sale",
    "上架": "on_sale",
    "paused": "paused",
    "暂停": "paused",
    "下架": "paused",
}


def _to_int(raw: str | None, column: str, errors: list[str], default: int | None = None) -> int | None:
    text = (raw or "").strip()
    if text == "":
        if default is None:
            errors.append(f"{column} 不能为空")
            return None
        return default
    try:
        value = int(text)
    except ValueError:
        errors.append(f"{column} 必须是整数（当前值：{text}）")
        return None
    if value < 0:
        errors.append(f"{column} 不能为负数")
        return None
    return value


def _to_float(
    raw: str | None, column: str, errors: list[str], default: float | None = None
) -> float | None:
    text = (raw or "").strip()
    if text == "":
        if default is None:
            errors.append(f"{column} 不能为空")
            return None
        return default
    try:
        value = float(text)
    except ValueError:
        errors.append(f"{column} 必须是数字（当前值：{text}）")
        return None
    if value < 0:
        errors.append(f"{column} 不能为负数")
        return None
    return value


def _validate_product(row: dict[str, str], ctx: dict) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    shop_id = _to_int(row.get("店铺ID"), "店铺ID", errors)
    if shop_id is not None and shop_id not in ctx["shop_ids"]:
        errors.append(f"店铺ID {shop_id} 不存在")

    name = (row.get("商品名称") or "").strip()
    if not name:
        errors.append("商品名称不能为空")
    elif len(name) > 128:
        errors.append("商品名称超过 128 字")

    category = (row.get("品类") or "").strip() or "未分类"
    if len(category) > 64:
        errors.append("品类超过 64 字")

    price = _to_float(row.get("售价"), "售价", errors, default=0.0)

    status_raw = (row.get("状态") or "").strip() or "on_sale"
    product_status = STATUS_MAP.get(status_raw)
    if product_status is None:
        errors.append(f"状态只能是 on_sale/paused（或在售/暂停），当前值：{status_raw}")

    note = (row.get("主推SKU说明") or "").strip() or None
    if note and len(note) > 255:
        errors.append("主推SKU说明超过 255 字")

    if errors:
        return None, errors
    return {
        "shop_id": shop_id,
        "name": name,
        "category": category,
        "price": Decimal(str(price)),
        "main_sku_note": note,
        "status": product_status,
    }, []


def _validate_sku(row: dict[str, str], ctx: dict) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    product_id = _to_int(row.get("商品ID"), "商品ID", errors)
    if product_id is not None and product_id not in ctx["product_ids"]:
        errors.append(f"商品ID {product_id} 不存在")

    spec_name = (row.get("规格名称") or "").strip()
    if not spec_name:
        errors.append("规格名称不能为空")
    elif len(spec_name) > 128:
        errors.append("规格名称超过 128 字")

    stock = _to_int(row.get("库存"), "库存", errors, default=0)
    threshold = _to_int(row.get("库存预警阈值"), "库存预警阈值", errors, default=10)
    price = _to_float(row.get("售价"), "售价", errors, default=0.0)

    if errors:
        return None, errors
    return {
        "product_id": product_id,
        "spec_name": spec_name,
        "stock": stock,
        "stock_threshold": threshold,
        "price": Decimal(str(price)),
    }, []


def _validate_metric(row: dict[str, str], ctx: dict) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    product_id = _to_int(row.get("商品ID"), "商品ID", errors)
    if product_id is not None and product_id not in ctx["product_ids"]:
        errors.append(f"商品ID {product_id} 不存在")

    period_note = (row.get("周期说明") or "").strip()
    if not period_note:
        errors.append("周期说明不能为空")
    elif len(period_note) > 64:
        errors.append("周期说明超过 64 字")

    gmv = _to_float(row.get("GMV"), "GMV", errors, default=0.0)
    impressions = _to_int(row.get("曝光"), "曝光", errors, default=0)
    clicks = _to_int(row.get("点击"), "点击", errors, default=0)
    conversions = _to_int(row.get("转化"), "转化", errors, default=0)
    roi = _to_float(row.get("ROI"), "ROI", errors, default=0.0)
    target_gmv = _to_float(row.get("目标GMV"), "目标GMV", errors, default=0.0)
    target_ctr = _to_float(row.get("目标CTR"), "目标CTR", errors, default=0.0)
    target_cvr = _to_float(row.get("目标CVR"), "目标CVR", errors, default=0.0)

    if not errors and clicks is not None and impressions is not None and clicks > impressions:
        errors.append("点击不能大于曝光")

    if errors:
        return None, errors
    return {
        "product_id": product_id,
        "period_note": period_note,
        "gmv": Decimal(str(gmv)),
        "impressions": impressions,
        "clicks": clicks,
        "conversions": conversions,
        "ctr": _ctr(impressions, clicks),
        "cvr": _cvr(clicks, conversions),
        "roi": Decimal(str(roi)),
        "target_gmv": Decimal(str(target_gmv)),
        "target_ctr": Decimal(str(target_ctr)),
        "target_cvr": Decimal(str(target_cvr)),
    }, []


VALIDATORS = {
    "product": _validate_product,
    "sku": _validate_sku,
    "metric": _validate_metric,
}


def _load_context(db: Session, import_type: str) -> dict:
    if import_type == "product":
        return {"shop_ids": set(db.execute(select(Shop.id)).scalars().all())}
    return {"product_ids": set(db.execute(select(Product.id)).scalars().all())}


def _check_headers(headers: list[str], import_type: str, label: str) -> None:
    required = TEMPLATES[import_type]["headers"]
    missing = [name for name in required if name not in headers]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{label} 缺少必需列：{'、'.join(missing)}（请下载模板对照）",
        )


def _rows_from_csv(raw: bytes, import_type: str) -> list[tuple[int, dict[str, str]]]:
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV 需使用 UTF-8 编码（Excel 请另存为「CSV UTF-8」）",
        ) from exc

    reader = csv.DictReader(io.StringIO(text))
    headers = [(name or "").strip() for name in (reader.fieldnames or [])]
    _check_headers(headers, import_type, "CSV")

    rows: list[tuple[int, dict[str, str]]] = []
    for line_number, raw_row in enumerate(reader, start=2):
        row = {
            (key or "").strip(): (value or "").strip()
            for key, value in raw_row.items()
            if key is not None
        }
        if not any(row.values()):
            continue
        rows.append((line_number, row))
    if not rows:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV 没有数据行")
    return rows


def _cell_text(value: object) -> str:
    """xlsx 单元格统一转字符串：整数值的浮点去掉 .0，日期转文本。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value).strip()


def _rows_from_xlsx(raw: bytes, import_type: str) -> list[tuple[int, dict[str, str]]]:
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 - 损坏文件统一提示
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无法解析 xlsx 文件，请确认文件为 Excel 格式",
        ) from exc

    try:
        sheet = workbook.worksheets[0] if workbook.worksheets else None
        if sheet is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="xlsx 没有工作表"
            )

        iterator = sheet.iter_rows(values_only=True)
        header_row = next(iterator, None)
        if header_row is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="xlsx 没有数据行"
            )

        headers = [_cell_text(cell) for cell in header_row]
        _check_headers([name for name in headers if name], import_type, "xlsx")

        rows: list[tuple[int, dict[str, str]]] = []
        for line_number, values in enumerate(iterator, start=2):
            row: dict[str, str] = {}
            for index, header in enumerate(headers):
                if not header:
                    continue
                cell = values[index] if index < len(values) else None
                row[header] = _cell_text(cell)
            if not any(row.values()):
                continue
            rows.append((line_number, row))
    finally:
        workbook.close()

    if not rows:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="xlsx 没有数据行")
    return rows


async def _read_rows(file: UploadFile, import_type: str) -> list[tuple[int, dict[str, str]]]:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文件为空")
    if len(raw) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="文件超过 5MB 限制"
        )

    suffix = Path(file.filename or "").suffix.lower()
    if suffix == ".xlsx":
        return _rows_from_xlsx(raw, import_type)
    if suffix in {"", ".csv"}:
        return _rows_from_csv(raw, import_type)

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="仅支持 .csv 或 .xlsx 文件",
    )


@router.get("/imports/templates/{import_type}.csv", summary="下载导入模板")
def download_template(import_type: str) -> Response:
    template = TEMPLATES.get(import_type)
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未知的导入类型")

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(template["headers"])
    content = "\ufeff" + buffer.getvalue()
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{template["filename"]}"'},
    )


@router.post(
    "/imports/{import_type}/preview",
    response_model=ImportPreviewOut,
    summary="上传解析预览（逐行校验，不落库）",
)
async def preview_import(
    import_type: ImportType,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ImportPreviewOut:
    rows = await _read_rows(file, import_type)
    ctx = _load_context(db, import_type)
    validator = VALIDATORS[import_type]

    result_rows: list[ImportRowOut] = []
    for line_number, values in rows:
        _, errors = validator(values, ctx)
        result_rows.append(
            ImportRowOut(row=line_number, valid=not errors, errors=errors, values=values)
        )
    valid_count = sum(1 for item in result_rows if item.valid)
    return ImportPreviewOut(
        type=import_type,
        total=len(result_rows),
        valid_count=valid_count,
        error_count=len(result_rows) - valid_count,
        rows=result_rows,
    )


@router.post(
    "/imports/{import_type}/commit",
    response_model=ImportCommitOut,
    summary="确认导入（错误行跳过并报告）",
)
async def commit_import(
    import_type: ImportType,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ImportCommitOut:
    rows = await _read_rows(file, import_type)
    ctx = _load_context(db, import_type)
    validator = VALIDATORS[import_type]

    created = 0
    errors: list[ImportErrorRow] = []
    for line_number, values in rows:
        data, row_errors = validator(values, ctx)
        if row_errors or data is None:
            errors.append(ImportErrorRow(row=line_number, reasons=row_errors))
            continue
        if import_type == "product":
            db.add(Product(**data))
        elif import_type == "sku":
            sku = SKU(**data)
            db.add(sku)
            db.flush()
            record_stock_movement(
                db,
                sku_id=sku.id,
                delta=sku.stock,
                stock_before=0,
                stock_after=sku.stock,
                reason="import",
                operator=current_user.username,
            )
        else:
            db.add(MetricRecord(**data))
        created += 1

    db.commit()
    return ImportCommitOut(created=created, skipped=len(errors), errors=errors)
