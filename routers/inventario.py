from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/inventario", tags=["Movimientos de Inventario"])


@router.get("/movimientos", response_model=List[schemas.MovimientoOut])
def listar_movimientos(
    producto_id:  Optional[int] = None,
    fecha_desde:  Optional[str] = None,
    fecha_hasta:  Optional[str] = None,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    q = db.query(models.MovimientoInventario)
    if producto_id:
        q = q.filter(models.MovimientoInventario.producto_id == producto_id)
    if fecha_desde:
        q = q.filter(models.MovimientoInventario.fecha >= fecha_desde)
    if fecha_hasta:
        q = q.filter(models.MovimientoInventario.fecha <= fecha_hasta + " 23:59:59")
    return q.order_by(models.MovimientoInventario.fecha.desc()).all()


@router.post("/entrada", response_model=schemas.MovimientoOut, status_code=201)
def registrar_entrada(
    data: schemas.EntradaInventario,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    producto = db.query(models.Producto).filter(models.Producto.id == data.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if data.cantidad <= 0:
        raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")

    stock_antes   = producto.stock_actual
    stock_despues = stock_antes + data.cantidad
    producto.stock_actual = stock_despues
    producto.updated_at   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    mov = models.MovimientoInventario(
        producto_id   = producto.id,
        tipo          = "entrada",
        cantidad      = data.cantidad,
        stock_antes   = stock_antes,
        stock_despues = stock_despues,
        motivo        = data.motivo,
        usuario_id    = current_user.id,
        notas         = data.notas,
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov


@router.post("/salida", response_model=schemas.MovimientoOut, status_code=201)
def registrar_salida(
    data: schemas.SalidaInventario,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    producto = db.query(models.Producto).filter(models.Producto.id == data.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if data.cantidad <= 0:
        raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")
    if data.cantidad > producto.stock_actual:
        raise HTTPException(status_code=400, detail=f"Stock insuficiente. Stock actual: {producto.stock_actual}")

    stock_antes   = producto.stock_actual
    stock_despues = stock_antes - data.cantidad
    producto.stock_actual = stock_despues
    producto.updated_at   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    mov = models.MovimientoInventario(
        producto_id   = producto.id,
        tipo          = "salida",
        cantidad      = data.cantidad,
        stock_antes   = stock_antes,
        stock_despues = stock_despues,
        motivo        = data.motivo,
        usuario_id    = current_user.id,
        notas         = data.notas,
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov


@router.post("/ajuste", response_model=schemas.MovimientoOut, status_code=201)
def ajustar_stock(
    data: schemas.AjusteInventario,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    producto = db.query(models.Producto).filter(models.Producto.id == data.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if data.nuevo_stock < 0:
        raise HTTPException(status_code=400, detail="El stock no puede ser negativo")

    stock_antes   = producto.stock_actual
    diferencia    = data.nuevo_stock - stock_antes
    producto.stock_actual = data.nuevo_stock
    producto.updated_at   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    mov = models.MovimientoInventario(
        producto_id   = producto.id,
        tipo          = "ajuste",
        cantidad      = abs(diferencia),
        stock_antes   = stock_antes,
        stock_despues = data.nuevo_stock,
        motivo        = "ajuste_manual",
        usuario_id    = current_user.id,
        notas         = data.notas,
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov
