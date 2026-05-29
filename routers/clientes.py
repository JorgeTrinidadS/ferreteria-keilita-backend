from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/clientes", tags=["Clientes"])


@router.get("", response_model=List[schemas.ClienteOut])
def listar(db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    return db.query(models.Cliente).filter(models.Cliente.activo == True).order_by(models.Cliente.nombre).all()


@router.get("/{cliente_id}", response_model=schemas.ClienteOut)
def obtener(cliente_id: int, db: Session = Depends(get_db), _=Depends(auth_utils.get_current_user)):
    c = db.query(models.Cliente).filter(models.Cliente.id == cliente_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return c


@router.post("", response_model=schemas.ClienteOut, status_code=201)
def crear(
    data: schemas.ClienteCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    cliente = models.Cliente(**data.model_dump())
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return cliente


@router.put("/{cliente_id}", response_model=schemas.ClienteOut)
def actualizar(
    cliente_id: int,
    data: schemas.ClienteUpdate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.get_current_user),
):
    c = db.query(models.Cliente).filter(models.Cliente.id == cliente_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(c, field, value)
    db.commit()
    db.refresh(c)
    return c
