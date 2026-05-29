from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/gastos", tags=["Gastos"])


@router.get("/categorias", response_model=List[schemas.CategoriaGastoOut])
def listar_categorias(db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    return db.query(models.CategoriaGasto).order_by(models.CategoriaGasto.nombre).all()


@router.get("", response_model=List[schemas.GastoOut])
def listar(
    fecha_desde:  Optional[str] = None,
    fecha_hasta:  Optional[str] = None,
    categoria_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    q = db.query(models.Gasto)
    if fecha_desde:
        q = q.filter(models.Gasto.fecha >= fecha_desde)
    if fecha_hasta:
        q = q.filter(models.Gasto.fecha <= fecha_hasta + " 23:59:59")
    if categoria_id:
        q = q.filter(models.Gasto.categoria_id == categoria_id)
    return q.order_by(models.Gasto.fecha.desc()).all()


@router.get("/{gasto_id}", response_model=schemas.GastoOut)
def obtener(gasto_id: int, db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    g = db.query(models.Gasto).filter(models.Gasto.id == gasto_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    return g


@router.post("", response_model=schemas.GastoOut, status_code=201)
def crear(
    data: schemas.GastoCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    if not db.query(models.CategoriaGasto).filter(models.CategoriaGasto.id == data.categoria_id).first():
        raise HTTPException(status_code=404, detail="Categoría de gasto no encontrada")

    gasto = models.Gasto(
        fecha        = data.fecha or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        descripcion  = data.descripcion,
        categoria_id = data.categoria_id,
        monto        = data.monto,
        metodo_pago  = data.metodo_pago,
        proveedor_id = data.proveedor_id,
        comprobante  = data.comprobante,
        notas        = data.notas,
        usuario_id   = current_user.id,
    )
    db.add(gasto)
    try:
        db.commit()
        db.refresh(gasto)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de datos: verifique que la categoría y el proveedor existan")
    return gasto


@router.put("/{gasto_id}", response_model=schemas.GastoOut)
def actualizar(
    gasto_id: int,
    data: schemas.GastoUpdate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    g = db.query(models.Gasto).filter(models.Gasto.id == gasto_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(g, field, value)
    try:
        db.commit()
        db.refresh(g)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de datos: verifique la categoría")
    return g


@router.delete("/{gasto_id}", status_code=204)
def eliminar(
    gasto_id: int,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.require_admin),
):
    g = db.query(models.Gasto).filter(models.Gasto.id == gasto_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    db.delete(g)
    db.commit()
