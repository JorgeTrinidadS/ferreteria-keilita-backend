from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(tags=["Inventario"])


# ─── CATEGORÍAS ──────────────────────────────────────────────────────────────

@router.get("/categorias", response_model=List[schemas.CategoriaOut])
def listar_categorias(db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    return db.query(models.Categoria).order_by(models.Categoria.nombre).all()


@router.post("/categorias", response_model=schemas.CategoriaOut, status_code=201)
def crear_categoria(
    data: schemas.CategoriaCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    if db.query(models.Categoria).filter(models.Categoria.nombre == data.nombre).first():
        raise HTTPException(status_code=400, detail="La categoría ya existe")
    cat = models.Categoria(**data.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.put("/categorias/{cat_id}", response_model=schemas.CategoriaOut)
def actualizar_categoria(
    cat_id: int,
    data: schemas.CategoriaCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    cat = db.query(models.Categoria).filter(models.Categoria.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    cat.nombre      = data.nombre
    cat.descripcion = data.descripcion
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/categorias/{cat_id}", status_code=204)
def eliminar_categoria(
    cat_id: int,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.require_admin),
):
    cat = db.query(models.Categoria).filter(models.Categoria.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    db.delete(cat)
    db.commit()


# ─── PROVEEDORES ─────────────────────────────────────────────────────────────

@router.get("/proveedores", response_model=List[schemas.ProveedorOut])
def listar_proveedores(db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    return db.query(models.Proveedor).filter(models.Proveedor.activo == True).order_by(models.Proveedor.nombre).all()


@router.post("/proveedores", response_model=schemas.ProveedorOut, status_code=201)
def crear_proveedor(
    data: schemas.ProveedorCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    proveedor = models.Proveedor(**data.model_dump())
    db.add(proveedor)
    db.commit()
    db.refresh(proveedor)
    return proveedor


@router.put("/proveedores/{proveedor_id}", response_model=schemas.ProveedorOut)
def actualizar_proveedor(
    proveedor_id: int,
    data: schemas.ProveedorUpdate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    p = db.query(models.Proveedor).filter(models.Proveedor.id == proveedor_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(p, field, value)
    db.commit()
    db.refresh(p)
    return p


# ─── PRODUCTOS ───────────────────────────────────────────────────────────────

@router.get("/productos/alertas/stock-bajo", response_model=List[schemas.ProductoOut])
def stock_bajo(db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    return db.query(models.Producto).filter(
        models.Producto.activo       == True,
        models.Producto.stock_minimo  > 0,
        models.Producto.stock_actual <= models.Producto.stock_minimo,
    ).order_by(models.Producto.nombre).all()


@router.get("/productos", response_model=List[schemas.ProductoOut])
def listar_productos(
    q:            Optional[str] = None,
    categoria_id: Optional[int] = None,
    solo_activos: bool          = True,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    query = db.query(models.Producto)
    if solo_activos:
        query = query.filter(models.Producto.activo == True)
    if categoria_id:
        query = query.filter(models.Producto.categoria_id == categoria_id)
    if q:
        query = query.filter(
            or_(
                models.Producto.nombre.ilike(f"%{q}%"),
                models.Producto.codigo.ilike(f"%{q}%"),
            )
        )
    return query.order_by(models.Producto.nombre).all()


@router.get("/productos/{producto_id}", response_model=schemas.ProductoOut)
def obtener_producto(producto_id: int, db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    p = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return p


@router.post("/productos", response_model=schemas.ProductoOut, status_code=201)
def crear_producto(
    data: schemas.ProductoCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    if data.codigo and db.query(models.Producto).filter(models.Producto.codigo == data.codigo).first():
        raise HTTPException(status_code=400, detail="El código ya está en uso")
    producto = models.Producto(**data.model_dump())
    db.add(producto)
    try:
        db.commit()
        db.refresh(producto)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de datos: verifique que la categoría y el proveedor existan")
    return producto


@router.put("/productos/{producto_id}", response_model=schemas.ProductoOut)
def actualizar_producto(
    producto_id: int,
    data: schemas.ProductoUpdate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    p = db.query(models.Producto).filter(models.Producto.id == producto_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(p, field, value)
    p.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        db.commit()
        db.refresh(p)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de datos: código duplicado o referencia inválida")
    return p
