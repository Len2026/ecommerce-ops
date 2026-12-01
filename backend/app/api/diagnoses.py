"""商品诊断：Mock 生成、查询、在线编辑、确认、归档。

所有查询强制按 product_id 隔离，禁止跨商品读数据。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import ai as ai_service
from app.api.serializers import diagnosis_out
from app.db import get_db
from app.models import Diagnosis, Product
from app.schemas import DiagnosisOut, DiagnosisUpdate

router = APIRouter(tags=["diagnoses"])


def _load_product(db: Session, product_id: int) -> Product:
    product = db.execute(
        select(Product)
        .options(selectinload(Product.skus), selectinload(Product.competitors))
        .where(Product.id == product_id)
    ).scalars().first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="商品不存在")
    return product


def _get_diagnosis(db: Session, diagnosis_id: int) -> Diagnosis:
    diagnosis = db.get(Diagnosis, diagnosis_id)
    if diagnosis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="诊断不存在")
    return diagnosis


@router.post(
    "/products/{product_id}/diagnoses/generate",
    response_model=DiagnosisOut,
    status_code=status.HTTP_201_CREATED,
    summary="生成商品诊断（Mock）",
)
def generate_diagnosis(product_id: int, db: Session = Depends(get_db)) -> DiagnosisOut:
    product = _load_product(db, product_id)
    content = ai_service.generate_diagnosis(product, list(product.competitors))
    diagnosis = Diagnosis(product_id=product.id, status="draft", **content)
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)
    return diagnosis_out(diagnosis)


@router.get(
    "/products/{product_id}/diagnoses",
    response_model=list[DiagnosisOut],
    summary="商品诊断列表（最新在前）",
)
def list_diagnoses(product_id: int, db: Session = Depends(get_db)) -> list[DiagnosisOut]:
    _load_product(db, product_id)
    rows = db.execute(
        select(Diagnosis)
        .where(Diagnosis.product_id == product_id)
        .order_by(Diagnosis.id.desc())
    ).scalars().all()
    return [diagnosis_out(d) for d in rows]


@router.get("/diagnoses/{diagnosis_id}", response_model=DiagnosisOut, summary="诊断详情")
def get_diagnosis(diagnosis_id: int, db: Session = Depends(get_db)) -> DiagnosisOut:
    return diagnosis_out(_get_diagnosis(db, diagnosis_id))


@router.put("/diagnoses/{diagnosis_id}", response_model=DiagnosisOut, summary="在线编辑保存诊断")
def update_diagnosis(
    diagnosis_id: int, payload: DiagnosisUpdate, db: Session = Depends(get_db)
) -> DiagnosisOut:
    diagnosis = _get_diagnosis(db, diagnosis_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is None:
            continue
        setattr(diagnosis, field, value)
    db.commit()
    db.refresh(diagnosis)
    return diagnosis_out(diagnosis)


@router.post("/diagnoses/{diagnosis_id}/confirm", response_model=DiagnosisOut, summary="确认诊断")
def confirm_diagnosis(diagnosis_id: int, db: Session = Depends(get_db)) -> DiagnosisOut:
    diagnosis = _get_diagnosis(db, diagnosis_id)
    diagnosis.status = "confirmed"
    db.commit()
    db.refresh(diagnosis)
    return diagnosis_out(diagnosis)


@router.post("/diagnoses/{diagnosis_id}/archive", response_model=DiagnosisOut, summary="归档诊断")
def archive_diagnosis(diagnosis_id: int, db: Session = Depends(get_db)) -> DiagnosisOut:
    diagnosis = _get_diagnosis(db, diagnosis_id)
    diagnosis.status = "archived"
    db.commit()
    db.refresh(diagnosis)
    return diagnosis_out(diagnosis)
