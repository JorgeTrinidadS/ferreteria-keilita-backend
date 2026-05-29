from datetime import datetime
from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from database import Base


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Usuario(Base):
    __tablename__ = "usuarios"
    id            = Column(Integer, primary_key=True, index=True)
    nombre        = Column(String, nullable=False)
    username      = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    rol           = Column(String, default="vendedor")
    activo        = Column(Boolean, default=True)
    created_at    = Column(String, default=_now)


class Categoria(Base):
    __tablename__ = "categorias"
    id          = Column(Integer, primary_key=True, index=True)
    nombre      = Column(String, unique=True, nullable=False)
    descripcion = Column(String)
    productos   = relationship("Producto", back_populates="categoria")


class Proveedor(Base):
    __tablename__ = "proveedores"
    id         = Column(Integer, primary_key=True, index=True)
    nombre     = Column(String, nullable=False)
    telefono   = Column(String)
    correo     = Column(String)
    direccion  = Column(String)
    activo     = Column(Boolean, default=True)
    created_at = Column(String, default=_now)


class Producto(Base):
    __tablename__  = "productos"
    __table_args__ = (
        CheckConstraint("precio_compra >= 0", name="ck_producto_precio_compra"),
        CheckConstraint("precio_venta >= 0",  name="ck_producto_precio_venta"),
        CheckConstraint("stock_actual >= 0",  name="ck_producto_stock_actual"),
        CheckConstraint("stock_minimo >= 0",  name="ck_producto_stock_minimo"),
    )
    id            = Column(Integer, primary_key=True, index=True)
    codigo        = Column(String, unique=True)
    nombre        = Column(String, nullable=False)
    descripcion   = Column(String)
    categoria_id  = Column(Integer, ForeignKey("categorias.id", ondelete="SET NULL"))
    proveedor_id  = Column(Integer, ForeignKey("proveedores.id", ondelete="SET NULL"))
    precio_compra = Column(Float, default=0)
    precio_venta  = Column(Float, default=0)
    stock_actual  = Column(Float, default=0)
    stock_minimo  = Column(Float, default=0)
    unidad_medida = Column(String, default="unidad")
    activo        = Column(Boolean, default=True)
    created_at    = Column(String, default=_now)
    updated_at    = Column(String, default=_now)
    categoria     = relationship("Categoria", back_populates="productos")
    proveedor     = relationship("Proveedor")


class MovimientoInventario(Base):
    __tablename__ = "movimientos_inventario"
    id              = Column(Integer, primary_key=True, index=True)
    producto_id     = Column(Integer, ForeignKey("productos.id"), nullable=False)
    tipo            = Column(String, nullable=False)
    cantidad        = Column(Float, nullable=False)
    stock_antes     = Column(Float, nullable=False)
    stock_despues   = Column(Float, nullable=False)
    motivo          = Column(String, nullable=False)
    referencia_tipo = Column(String)
    referencia_id   = Column(Integer)
    usuario_id      = Column(Integer, ForeignKey("usuarios.id"))
    notas           = Column(String)
    fecha           = Column(String, default=_now)
    producto        = relationship("Producto")


class Cliente(Base):
    __tablename__ = "clientes"
    id         = Column(Integer, primary_key=True, index=True)
    nombre     = Column(String, nullable=False)
    telefono   = Column(String)
    correo     = Column(String)
    direccion  = Column(String)
    activo     = Column(Boolean, default=True)
    created_at = Column(String, default=_now)


class Venta(Base):
    __tablename__ = "ventas"
    id          = Column(Integer, primary_key=True, index=True)
    fecha       = Column(String, default=_now)
    cliente_id  = Column(Integer, ForeignKey("clientes.id"))
    usuario_id  = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    subtotal    = Column(Float, default=0)
    descuento   = Column(Float, default=0)
    total       = Column(Float, default=0)
    metodo_pago = Column(String, nullable=False)
    estado      = Column(String, default="completada")
    notas       = Column(String)
    created_at  = Column(String, default=_now)
    cliente     = relationship("Cliente")
    items       = relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"
    id              = Column(Integer, primary_key=True, index=True)
    venta_id        = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    producto_id     = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad        = Column(Float, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    descuento       = Column(Float, default=0)
    subtotal        = Column(Float, nullable=False)
    venta           = relationship("Venta", back_populates="items")
    producto        = relationship("Producto")


class CategoriaGasto(Base):
    __tablename__ = "categorias_gasto"
    id     = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, nullable=False)


class Gasto(Base):
    __tablename__  = "gastos"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_gasto_monto"),
    )
    id           = Column(Integer, primary_key=True, index=True)
    fecha        = Column(String, default=_now)
    descripcion  = Column(String, nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias_gasto.id"), nullable=False)
    monto        = Column(Float, nullable=False)
    metodo_pago  = Column(String, default="efectivo")
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"))
    usuario_id   = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    comprobante  = Column(String)
    notas        = Column(String)
    created_at   = Column(String, default=_now)
    categoria    = relationship("CategoriaGasto")


class CuentaPorCobrar(Base):
    __tablename__  = "cuentas_por_cobrar"
    __table_args__ = (
        CheckConstraint("monto_total > 0",      name="ck_cuenta_monto_total"),
        CheckConstraint("monto_pagado >= 0",    name="ck_cuenta_monto_pagado"),
        CheckConstraint("saldo_pendiente >= 0", name="ck_cuenta_saldo_pendiente"),
    )
    id                = Column(Integer, primary_key=True, index=True)
    cliente_id        = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    venta_id          = Column(Integer, ForeignKey("ventas.id"))
    descripcion       = Column(String, nullable=False)
    monto_total       = Column(Float, nullable=False)
    monto_pagado      = Column(Float, default=0)
    saldo_pendiente   = Column(Float, nullable=False)
    fecha_credito     = Column(String, default=_now)
    fecha_vencimiento = Column(String)
    estado            = Column(String, default="pendiente")
    usuario_id        = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    notas             = Column(String)
    created_at        = Column(String, default=_now)
    cliente           = relationship("Cliente")
    pagos             = relationship("PagoCuentaCobrar", back_populates="cuenta")


class PagoCuentaCobrar(Base):
    __tablename__  = "pagos_cuentas_cobrar"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_pago_monto"),
    )
    id          = Column(Integer, primary_key=True, index=True)
    cuenta_id   = Column(Integer, ForeignKey("cuentas_por_cobrar.id"), nullable=False)
    fecha_pago  = Column(String, default=_now)
    monto       = Column(Float, nullable=False)
    metodo_pago = Column(String, default="efectivo")
    notas       = Column(String)
    usuario_id  = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    created_at  = Column(String, default=_now)
    cuenta      = relationship("CuentaPorCobrar", back_populates="pagos")
