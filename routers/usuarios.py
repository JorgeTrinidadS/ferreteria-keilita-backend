from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import auth as auth_utils
import models
import schemas
from database import get_db

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.get("", response_model=List[schemas.UsuarioOut])
def listar(db: Session = Depends(get_db), _=Depends(auth_utils.require_admin)):
    return db.query(models.Usuario).all()


@router.post("", response_model=schemas.UsuarioOut, status_code=201)
def crear(
    data: schemas.UsuarioCreate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.require_admin),
):
    if db.query(models.Usuario).filter(models.Usuario.username == data.username).first():
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")

    usuario = models.Usuario(
        nombre=data.nombre,
        username=data.username,
        password_hash=auth_utils.hash_password(data.password),
        rol=data.rol,
    )
    db.add(usuario)
    try:
        db.commit()
        db.refresh(usuario)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
    return usuario


@router.put("/{usuario_id}", response_model=schemas.UsuarioOut)
def actualizar(
    usuario_id: int,
    data: schemas.UsuarioUpdate,
    db: Session = Depends(get_db),
    _=Depends(auth_utils.require_admin),
):
    usuario = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if data.nombre   is not None: usuario.nombre        = data.nombre
    if data.rol      is not None: usuario.rol           = data.rol
    if data.activo   is not None: usuario.activo        = data.activo
    if data.password is not None: usuario.password_hash = auth_utils.hash_password(data.password)

    try:
        db.commit()
        db.refresh(usuario)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error al actualizar usuario")
    return usuario
