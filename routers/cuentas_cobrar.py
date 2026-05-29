from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/cuentas-cobrar", tags=["Cuentas por Cobrar"])


@router.get("", response_model=List[schemas.CuentaCobrarOut])
def listar(
    estado:     Optional[str] = None,
    cliente_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    q = db.query(models.CuentaPorCobrar)
    if estado:
        q = q.filter(models.CuentaPorCobrar.estado == estado)
    if cliente_id:
        q = q.filter(models.CuentaPorCobrar.cliente_id == cliente_id)
    return q.order_by(models.CuentaPorCobrar.fecha_credito.desc()).all()


@router.get("/{cuenta_id}", response_model=schemas.CuentaCobrarOut)
def obtener(cuenta_id: int, db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    c = db.query(models.CuentaPorCobrar).filter(models.CuentaPorCobrar.id == cuenta_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return c


@router.post("", response_model=schemas.CuentaCobrarOut, status_code=201)
def crear(
    data: schemas.CuentaCobrarCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    if not db.query(models.Cliente).filter(models.Cliente.id == data.cliente_id).first():
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    cuenta = models.CuentaPorCobrar(
        cliente_id        = data.cliente_id,
        descripcion       = data.descripcion,
        monto_total       = data.monto_total,
        monto_pagado      = 0,
        saldo_pendiente   = data.monto_total,
        fecha_vencimiento = data.fecha_vencimiento,
        notas             = data.notas,
        usuario_id        = current_user.id,
    )
    db.add(cuenta)
    try:
        db.commit()
        db.refresh(cuenta)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de datos: verifique que el cliente exista")
    return cuenta


@router.post("/{cuenta_id}/pagos", response_model=schemas.CuentaCobrarOut)
def registrar_pago(
    cuenta_id: int,
    data: schemas.PagoCuentaCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    cuenta = db.query(models.CuentaPorCobrar).filter(models.CuentaPorCobrar.id == cuenta_id).first()
    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    if cuenta.estado == "pagado":
        raise HTTPException(status_code=400, detail="Esta cuenta ya está completamente pagada")
    if data.monto <= 0:
        raise HTTPException(status_code=400, detail="El monto del pago debe ser mayor a 0")
    if round(data.monto, 2) > round(cuenta.saldo_pendiente, 2):
        raise HTTPException(
            status_code=400,
            detail=f"El monto ({data.monto}) excede el saldo pendiente ({cuenta.saldo_pendiente:.2f})",
        )

    db.add(models.PagoCuentaCobrar(
        cuenta_id   = cuenta_id,
        monto       = data.monto,
        metodo_pago = data.metodo_pago,
        notas       = data.notas,
        usuario_id  = current_user.id,
    ))

    cuenta.monto_pagado    = round(cuenta.monto_pagado + data.monto, 2)
    cuenta.saldo_pendiente = round(cuenta.saldo_pendiente - data.monto, 2)
    cuenta.estado = "pagado" if cuenta.saldo_pendiente <= 0 else "parcial"
    if cuenta.saldo_pendiente < 0:
        cuenta.saldo_pendiente = 0

    db.commit()
    db.refresh(cuenta)
    return cuenta
