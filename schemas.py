from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import List, Literal, Optional

_orm = ConfigDict(from_attributes=True)

# ─── ENUMS COMPARTIDOS ───────────────────────────────────────────────────────

MetodoPagoVenta  = Literal["efectivo", "tarjeta", "transferencia", "credito"]
MetodoPagoGasto  = Literal["efectivo", "tarjeta", "transferencia", "cheque"]
MetodoPagoPago   = Literal["efectivo", "tarjeta", "transferencia"]
MotivoInventario = Literal["compra", "devolucion", "ajuste_manual", "donacion"]
MotivoSalida     = Literal["merma", "daño", "robo", "devolucion_proveedor", "ajuste_manual", "venta_manual"]
Rol              = Literal["admin", "vendedor"]


# ─── USUARIO ─────────────────────────────────────────────────────────────────

class UsuarioCreate(BaseModel):
    nombre:   str = Field(..., min_length=2, max_length=100)
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    rol:      Rol = "vendedor"

    @field_validator("nombre", "username", mode="before")
    @classmethod
    def strip_spaces(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("username", mode="after")
    @classmethod
    def to_lowercase(cls, v: str) -> str:
        return v.lower()


class UsuarioUpdate(BaseModel):
    nombre:   Optional[str]  = Field(None, min_length=2, max_length=100)
    password: Optional[str]  = Field(None, min_length=6)
    rol:      Optional[Rol]  = None
    activo:   Optional[bool] = None

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v


class UsuarioOut(BaseModel):
    model_config = _orm
    id:         int
    nombre:     str
    username:   str
    rol:        str
    activo:     bool
    created_at: str


# ─── CATEGORÍA PRODUCTO ───────────────────────────────────────────────────────

class CategoriaCreate(BaseModel):
    nombre:      str = Field(..., min_length=1, max_length=100)
    descripcion: Optional[str] = None

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v


class CategoriaOut(BaseModel):
    model_config = _orm
    id:          int
    nombre:      str
    descripcion: Optional[str]


# ─── PROVEEDOR ───────────────────────────────────────────────────────────────

class ProveedorCreate(BaseModel):
    nombre:    str = Field(..., min_length=1, max_length=200)
    telefono:  Optional[str] = None
    correo:    Optional[str] = None
    direccion: Optional[str] = None

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v


class ProveedorUpdate(BaseModel):
    nombre:    Optional[str]  = Field(None, min_length=1, max_length=200)
    telefono:  Optional[str]  = None
    correo:    Optional[str]  = None
    direccion: Optional[str]  = None
    activo:    Optional[bool] = None


class ProveedorOut(BaseModel):
    model_config = _orm
    id:        int
    nombre:    str
    telefono:  Optional[str]
    correo:    Optional[str]
    direccion: Optional[str]
    activo:    bool


# ─── PRODUCTO ────────────────────────────────────────────────────────────────

class ProductoCreate(BaseModel):
    codigo:        Optional[str]   = None
    nombre:        str             = Field(..., min_length=1, max_length=200)
    descripcion:   Optional[str]   = None
    categoria_id:  Optional[int]   = Field(None, gt=0)
    proveedor_id:  Optional[int]   = Field(None, gt=0)
    precio_compra: float           = Field(0, ge=0)
    precio_venta:  float           = Field(0, ge=0)
    stock_actual:  float           = Field(0, ge=0)
    stock_minimo:  float           = Field(0, ge=0)
    unidad_medida: str             = "unidad"

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("codigo", mode="before")
    @classmethod
    def strip_codigo(cls, v):
        return v.strip() if isinstance(v, str) and v.strip() else None


class ProductoUpdate(BaseModel):
    codigo:        Optional[str]   = None
    nombre:        Optional[str]   = Field(None, min_length=1, max_length=200)
    descripcion:   Optional[str]   = None
    categoria_id:  Optional[int]   = Field(None, gt=0)
    proveedor_id:  Optional[int]   = Field(None, gt=0)
    precio_compra: Optional[float] = Field(None, ge=0)
    precio_venta:  Optional[float] = Field(None, ge=0)
    stock_minimo:  Optional[float] = Field(None, ge=0)
    unidad_medida: Optional[str]   = None
    activo:        Optional[bool]  = None

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v


class ProductoOut(BaseModel):
    model_config = _orm
    id:            int
    codigo:        Optional[str]
    nombre:        str
    descripcion:   Optional[str]
    categoria_id:  Optional[int]
    proveedor_id:  Optional[int]
    precio_compra: float
    precio_venta:  float
    stock_actual:  float
    stock_minimo:  float
    unidad_medida: str
    activo:        bool
    created_at:    str
    updated_at:    str


# ─── MOVIMIENTO INVENTARIO ───────────────────────────────────────────────────

class EntradaInventario(BaseModel):
    producto_id: int   = Field(..., gt=0)
    cantidad:    float = Field(..., gt=0, description="Cantidad a ingresar; debe ser mayor que 0")
    motivo:      MotivoInventario = "compra"
    notas:       Optional[str] = None


class SalidaInventario(BaseModel):
    producto_id: int   = Field(..., gt=0)
    cantidad:    float = Field(..., gt=0, description="Cantidad a retirar; debe ser mayor que 0")
    motivo:      MotivoSalida = "merma"
    notas:       Optional[str] = None


class AjusteInventario(BaseModel):
    producto_id: int   = Field(..., gt=0)
    nuevo_stock: float = Field(..., ge=0, description="Nuevo stock; no puede ser negativo")
    notas:       Optional[str] = None


class MovimientoOut(BaseModel):
    model_config = _orm
    id:            int
    producto_id:   int
    tipo:          str
    cantidad:      float
    stock_antes:   float
    stock_despues: float
    motivo:        str
    notas:         Optional[str]
    usuario_id:    Optional[int]
    fecha:         str


# ─── CLIENTE ─────────────────────────────────────────────────────────────────

class ClienteCreate(BaseModel):
    nombre:    str = Field(..., min_length=1, max_length=200)
    telefono:  Optional[str] = None
    correo:    Optional[str] = None
    direccion: Optional[str] = None

    @field_validator("nombre", mode="before")
    @classmethod
    def strip_nombre(cls, v):
        return v.strip() if isinstance(v, str) else v


class ClienteUpdate(BaseModel):
    nombre:    Optional[str]  = Field(None, min_length=1, max_length=200)
    telefono:  Optional[str]  = None
    correo:    Optional[str]  = None
    direccion: Optional[str]  = None
    activo:    Optional[bool] = None


class ClienteOut(BaseModel):
    model_config = _orm
    id:        int
    nombre:    str
    telefono:  Optional[str]
    correo:    Optional[str]
    direccion: Optional[str]
    activo:    bool


# ─── VENTA ───────────────────────────────────────────────────────────────────

class DetalleVentaCreate(BaseModel):
    producto_id:     int   = Field(..., gt=0)
    cantidad:        float = Field(..., gt=0)
    precio_unitario: float = Field(..., ge=0)
    descuento:       float = Field(0, ge=0)


class VentaCreate(BaseModel):
    cliente_id:  Optional[int]          = Field(None, gt=0)
    metodo_pago: MetodoPagoVenta
    descuento:   float                  = Field(0, ge=0)
    notas:       Optional[str]          = None
    items:       List[DetalleVentaCreate]

    @field_validator("items")
    @classmethod
    def items_no_vacios(cls, v):
        if not v:
            raise ValueError("La venta debe tener al menos un producto")
        return v


class DetalleVentaOut(BaseModel):
    model_config = _orm
    id:              int
    producto_id:     int
    cantidad:        float
    precio_unitario: float
    descuento:       float
    subtotal:        float


class VentaOut(BaseModel):
    model_config = _orm
    id:          int
    fecha:       str
    cliente_id:  Optional[int]
    usuario_id:  int
    subtotal:    float
    descuento:   float
    total:       float
    metodo_pago: str
    estado:      str
    notas:       Optional[str]
    items:       List[DetalleVentaOut] = []


# ─── GASTOS ──────────────────────────────────────────────────────────────────

class CategoriaGastoOut(BaseModel):
    model_config = _orm
    id:     int
    nombre: str


class GastoCreate(BaseModel):
    descripcion:  str           = Field(..., min_length=1, max_length=500)
    categoria_id: int           = Field(..., gt=0)
    monto:        float         = Field(..., gt=0)
    metodo_pago:  MetodoPagoGasto = "efectivo"
    proveedor_id: Optional[int] = Field(None, gt=0)
    comprobante:  Optional[str] = None
    notas:        Optional[str] = None
    fecha:        Optional[str] = None

    @field_validator("descripcion", mode="before")
    @classmethod
    def strip_descripcion(cls, v):
        return v.strip() if isinstance(v, str) else v


class GastoUpdate(BaseModel):
    descripcion:  Optional[str]          = Field(None, min_length=1, max_length=500)
    categoria_id: Optional[int]          = Field(None, gt=0)
    monto:        Optional[float]        = Field(None, gt=0)
    metodo_pago:  Optional[MetodoPagoGasto] = None
    comprobante:  Optional[str]          = None
    notas:        Optional[str]          = None


class GastoOut(BaseModel):
    model_config = _orm
    id:           int
    fecha:        str
    descripcion:  str
    categoria_id: int
    monto:        float
    metodo_pago:  str
    proveedor_id: Optional[int]
    comprobante:  Optional[str]
    notas:        Optional[str]
    usuario_id:   int


# ─── CUENTAS POR COBRAR ───────────────────────────────────────────────────────

class CuentaCobrarCreate(BaseModel):
    cliente_id:        int   = Field(..., gt=0)
    descripcion:       str   = Field(..., min_length=1, max_length=500)
    monto_total:       float = Field(..., gt=0)
    fecha_vencimiento: Optional[str] = None
    notas:             Optional[str] = None


class PagoCuentaCreate(BaseModel):
    monto:       float          = Field(..., gt=0)
    metodo_pago: MetodoPagoPago = "efectivo"
    notas:       Optional[str]  = None


class PagoCuentaOut(BaseModel):
    model_config = _orm
    id:          int
    cuenta_id:   int
    fecha_pago:  str
    monto:       float
    metodo_pago: str
    notas:       Optional[str]


class CuentaCobrarOut(BaseModel):
    model_config = _orm
    id:                int
    cliente_id:        int
    venta_id:          Optional[int]
    descripcion:       str
    monto_total:       float
    monto_pagado:      float
    saldo_pendiente:   float
    fecha_credito:     str
    fecha_vencimiento: Optional[str]
    estado:            str
    notas:             Optional[str]
    pagos:             List[PagoCuentaOut] = []


# ─── AUTH ─────────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type:   str
    usuario:      UsuarioOut
