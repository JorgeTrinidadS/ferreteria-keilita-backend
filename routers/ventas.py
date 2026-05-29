from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/ventas", tags=["Ventas"])


@router.get("", response_model=List[schemas.VentaOut])
def listar(
    fecha_desde: Optional[str] = None,
    fecha_hasta: Optional[str] = None,
    cliente_id:  Optional[int] = None,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    q = db.query(models.Venta)
    if fecha_desde:
        q = q.filter(models.Venta.fecha >= fecha_desde)
    if fecha_hasta:
        q = q.filter(models.Venta.fecha <= fecha_hasta + " 23:59:59")
    if cliente_id:
        q = q.filter(models.Venta.cliente_id == cliente_id)
    return q.order_by(models.Venta.fecha.desc()).all()


@router.get("/{venta_id}", response_model=schemas.VentaOut)
def obtener(venta_id: int, db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    return venta


@router.post("", response_model=schemas.VentaOut, status_code=201)
def crear(
    data: schemas.VentaCreate,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    if not data.items:
        raise HTTPException(status_code=400, detail="La venta debe tener al menos un producto")

    if data.metodo_pago == "credito" and not data.cliente_id:
        raise HTTPException(status_code=400, detail="Las ventas a crédito requieren un cliente registrado")

    subtotal      = 0.0
    items_validos = []
    for item in data.items:
        producto = db.query(models.Producto).filter(
            models.Producto.id     == item.producto_id,
            models.Producto.activo == True,
        ).first()
        if not producto:
            raise HTTPException(status_code=404, detail=f"Producto id={item.producto_id} no encontrado")
        if producto.stock_actual < item.cantidad:
            raise HTTPException(
                status_code=400,
                detail=f"Stock insuficiente para '{producto.nombre}': disponible={producto.stock_actual}, solicitado={item.cantidad}",
            )
        item_bruto = round(item.precio_unitario * item.cantidad, 2)
        if item.descuento > item_bruto:
            raise HTTPException(
                status_code=400,
                detail=f"El descuento de '{producto.nombre}' ({item.descuento}) excede su subtotal ({item_bruto})",
            )
        item_sub = round(item_bruto - item.descuento, 2)
        subtotal += item_sub
        items_validos.append((producto, item, item_sub))

    if data.descuento > subtotal:
        raise HTTPException(
            status_code=400,
            detail=f"El descuento global ({data.descuento}) excede el subtotal ({subtotal:.2f})",
        )
    total = round(subtotal - data.descuento, 2)
    now   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    venta = models.Venta(
        cliente_id  = data.cliente_id,
        usuario_id  = current_user.id,
        subtotal    = subtotal,
        descuento   = data.descuento,
        total       = total,
        metodo_pago = data.metodo_pago,
        notas       = data.notas,
    )
    db.add(venta)
    db.flush()  # obtener venta.id antes de commit

    for producto, item, item_sub in items_validos:
        db.add(models.DetalleVenta(
            venta_id        = venta.id,
            producto_id     = item.producto_id,
            cantidad        = item.cantidad,
            precio_unitario = item.precio_unitario,
            descuento       = item.descuento,
            subtotal        = item_sub,
        ))

        stock_antes   = producto.stock_actual
        stock_despues = round(stock_antes - item.cantidad, 4)
        producto.stock_actual = stock_despues
        producto.updated_at   = now

        db.add(models.MovimientoInventario(
            producto_id     = producto.id,
            tipo            = "salida",
            cantidad        = item.cantidad,
            stock_antes     = stock_antes,
            stock_despues   = stock_despues,
            motivo          = "venta",
            referencia_tipo = "venta",
            referencia_id   = venta.id,
            usuario_id      = current_user.id,
        ))

    if data.metodo_pago == "credito":
        db.add(models.CuentaPorCobrar(
            cliente_id      = data.cliente_id,
            venta_id        = venta.id,
            descripcion     = f"Venta a crédito #{venta.id}",
            monto_total     = total,
            monto_pagado    = 0,
            saldo_pendiente = total,
            usuario_id      = current_user.id,
        ))

    try:
        db.commit()
        db.refresh(venta)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error al registrar la venta: verifique los datos")
    return venta


@router.put("/{venta_id}/anular", response_model=schemas.VentaOut)
def anular(
    venta_id: int,
    db: Session = Depends(get_db),
    current_user: models.Usuario = Depends(auth_utils.get_current_user),
):
    venta = db.query(models.Venta).filter(models.Venta.id == venta_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if venta.estado == "anulada":
        raise HTTPException(status_code=400, detail="La venta ya está anulada")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for detalle in venta.items:
        producto = db.query(models.Producto).filter(models.Producto.id == detalle.producto_id).first()
        stock_antes   = producto.stock_actual
        stock_despues = round(stock_antes + detalle.cantidad, 4)
        producto.stock_actual = stock_despues
        producto.updated_at   = now

        db.add(models.MovimientoInventario(
            producto_id     = producto.id,
            tipo            = "entrada",
            cantidad        = detalle.cantidad,
            stock_antes     = stock_antes,
            stock_despues   = stock_despues,
            motivo          = "devolucion",
            referencia_tipo = "venta",
            referencia_id   = venta.id,
            usuario_id      = current_user.id,
            notas           = f"Anulación de venta #{venta.id}",
        ))

    cuenta = db.query(models.CuentaPorCobrar).filter(
        models.CuentaPorCobrar.venta_id == venta.id,
        models.CuentaPorCobrar.estado   != "pagado",
    ).first()
    if cuenta:
        cuenta.notas = f"Cancelada por anulación de venta #{venta.id}"
        cuenta.estado = "pagado"

    venta.estado = "anulada"
    db.commit()
    db.refresh(venta)
    return venta
