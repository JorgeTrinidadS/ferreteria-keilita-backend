from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

import auth as auth_utils
import models
from database import get_db

router = APIRouter(prefix="/reportes", tags=["Reportes"])


@router.get("/resumen")
def resumen_financiero(
    fecha_desde: str = Query(..., description="Fecha inicio YYYY-MM-DD"),
    fecha_hasta: str = Query(..., description="Fecha fin YYYY-MM-DD"),
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    hasta_full = fecha_hasta + " 23:59:59"

    total_ventas = db.query(func.coalesce(func.sum(models.Venta.total), 0)).filter(
        models.Venta.estado == "completada",
        models.Venta.fecha  >= fecha_desde,
        models.Venta.fecha  <= hasta_full,
    ).scalar()

    cantidad_ventas = db.query(func.count(models.Venta.id)).filter(
        models.Venta.estado == "completada",
        models.Venta.fecha  >= fecha_desde,
        models.Venta.fecha  <= hasta_full,
    ).scalar()

    total_gastos = db.query(func.coalesce(func.sum(models.Gasto.monto), 0)).filter(
        models.Gasto.fecha >= fecha_desde,
        models.Gasto.fecha <= hasta_full,
    ).scalar()

    cuentas_pendientes = db.query(func.coalesce(func.sum(models.CuentaPorCobrar.saldo_pendiente), 0)).filter(
        models.CuentaPorCobrar.estado.in_(["pendiente", "parcial"]),
    ).scalar()

    return {
        "periodo":             {"desde": fecha_desde, "hasta": fecha_hasta},
        "total_ventas":        round(total_ventas, 2),
        "total_gastos":        round(total_gastos, 2),
        "ganancia_neta":       round(total_ventas - total_gastos, 2),
        "cantidad_ventas":     cantidad_ventas,
        "cuentas_pendientes":  round(cuentas_pendientes, 2),
    }


@router.get("/ventas-por-dia")
def ventas_por_dia(
    fecha_desde: str = Query(...),
    fecha_hasta: str = Query(...),
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    rows = db.query(
        func.date(models.Venta.fecha).label("dia"),
        func.sum(models.Venta.total).label("total"),
        func.count(models.Venta.id).label("cantidad"),
    ).filter(
        models.Venta.estado == "completada",
        models.Venta.fecha  >= fecha_desde,
        models.Venta.fecha  <= fecha_hasta + " 23:59:59",
    ).group_by(func.date(models.Venta.fecha)).order_by("dia").all()

    return [{"dia": r.dia, "total": round(r.total, 2), "cantidad": r.cantidad} for r in rows]


@router.get("/productos-mas-vendidos")
def productos_mas_vendidos(
    fecha_desde: str = Query(...),
    fecha_hasta: str = Query(...),
    limite:      int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    rows = db.query(
        models.Producto.id,
        models.Producto.nombre,
        models.Producto.unidad_medida,
        func.sum(models.DetalleVenta.cantidad).label("total_vendido"),
        func.sum(models.DetalleVenta.subtotal).label("total_ingresos"),
    ).join(
        models.DetalleVenta, models.DetalleVenta.producto_id == models.Producto.id,
    ).join(
        models.Venta, and_(
            models.Venta.id     == models.DetalleVenta.venta_id,
            models.Venta.estado == "completada",
            models.Venta.fecha  >= fecha_desde,
            models.Venta.fecha  <= fecha_hasta + " 23:59:59",
        ),
    ).group_by(models.Producto.id).order_by(
        func.sum(models.DetalleVenta.cantidad).desc()
    ).limit(limite).all()

    return [
        {
            "producto_id":    r.id,
            "nombre":         r.nombre,
            "unidad_medida":  r.unidad_medida,
            "total_vendido":  round(r.total_vendido, 2),
            "total_ingresos": round(r.total_ingresos, 2),
        }
        for r in rows
    ]


@router.get("/inventario")
def reporte_inventario(
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    productos = db.query(models.Producto).filter(models.Producto.activo == True).all()
    stock_bajo = [p for p in productos if p.stock_minimo > 0 and p.stock_actual <= p.stock_minimo]

    return {
        "total_productos_activos": len(productos),
        "productos_stock_bajo":    len(stock_bajo),
        "valor_inventario":        round(sum(p.stock_actual * p.precio_compra for p in productos), 2),
        "alertas_stock": [
            {
                "id":            p.id,
                "nombre":        p.nombre,
                "stock_actual":  p.stock_actual,
                "stock_minimo":  p.stock_minimo,
                "unidad_medida": p.unidad_medida,
            }
            for p in stock_bajo
        ],
    }


@router.get("/gastos-por-categoria")
def gastos_por_categoria(
    fecha_desde: str = Query(...),
    fecha_hasta: str = Query(...),
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    rows = db.query(
        models.CategoriaGasto.nombre,
        func.sum(models.Gasto.monto).label("total"),
        func.count(models.Gasto.id).label("cantidad"),
    ).join(
        models.Gasto, models.Gasto.categoria_id == models.CategoriaGasto.id,
    ).filter(
        models.Gasto.fecha >= fecha_desde,
        models.Gasto.fecha <= fecha_hasta + " 23:59:59",
    ).group_by(models.CategoriaGasto.nombre).order_by(
        func.sum(models.Gasto.monto).desc()
    ).all()

    return [{"categoria": r.nombre, "total": round(r.total, 2), "cantidad": r.cantidad} for r in rows]
