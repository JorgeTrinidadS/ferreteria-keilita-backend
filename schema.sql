-- ============================================================
-- FERRETERÍA KEILITA — Esquema de Base de Datos
-- Motor: SQLite 3 (modo WAL para soporte de 2-5 usuarios)
-- ============================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;


-- ============================================================
-- MÓDULO: USUARIOS DEL SISTEMA
-- ============================================================
CREATE TABLE IF NOT EXISTS usuarios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre        TEXT    NOT NULL,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    rol           TEXT    NOT NULL DEFAULT 'vendedor'
                          CHECK(rol IN ('admin', 'vendedor')),
    activo        INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);


-- ============================================================
-- MÓDULO: INVENTARIO
-- ============================================================

CREATE TABLE IF NOT EXISTS categorias (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT NOT NULL UNIQUE,
    descripcion TEXT
);

CREATE TABLE IF NOT EXISTS proveedores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre     TEXT    NOT NULL,
    telefono   TEXT,
    correo     TEXT,
    direccion  TEXT,
    activo     INTEGER NOT NULL DEFAULT 1,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS productos (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo         TEXT UNIQUE,              -- código de barras o código interno
    nombre         TEXT    NOT NULL,
    descripcion    TEXT,
    categoria_id   INTEGER REFERENCES categorias(id)  ON DELETE SET NULL,
    proveedor_id   INTEGER REFERENCES proveedores(id) ON DELETE SET NULL,
    precio_compra  REAL    NOT NULL DEFAULT 0,
    precio_venta   REAL    NOT NULL DEFAULT 0,
    stock_actual   REAL    NOT NULL DEFAULT 0,
    stock_minimo   REAL    NOT NULL DEFAULT 0,  -- umbral para alerta de stock bajo
    unidad_medida  TEXT    NOT NULL DEFAULT 'unidad',  -- unidad, metro, libra, kg, etc.
    activo         INTEGER NOT NULL DEFAULT 1,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Registra cada entrada o salida de inventario para trazabilidad completa
CREATE TABLE IF NOT EXISTS movimientos_inventario (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id     INTEGER NOT NULL REFERENCES productos(id),
    tipo            TEXT    NOT NULL CHECK(tipo IN ('entrada', 'salida', 'ajuste')),
    cantidad        REAL    NOT NULL,
    stock_antes     REAL    NOT NULL,
    stock_despues   REAL    NOT NULL,
    motivo          TEXT    NOT NULL,  -- 'venta', 'compra', 'ajuste_manual', 'devolucion'
    referencia_tipo TEXT,             -- 'venta' | 'gasto' | 'ajuste_manual'
    referencia_id   INTEGER,          -- FK lógica al id de venta o gasto origen
    usuario_id      INTEGER REFERENCES usuarios(id),
    notas           TEXT,
    fecha           TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);


-- ============================================================
-- MÓDULO: VENTAS
-- ============================================================

CREATE TABLE IF NOT EXISTS clientes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre     TEXT    NOT NULL,
    telefono   TEXT,
    correo     TEXT,
    direccion  TEXT,
    activo     INTEGER NOT NULL DEFAULT 1,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS ventas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    cliente_id  INTEGER REFERENCES clientes(id),  -- NULL para ventas rápidas sin cliente registrado
    usuario_id  INTEGER NOT NULL REFERENCES usuarios(id),
    subtotal    REAL    NOT NULL DEFAULT 0,
    descuento   REAL    NOT NULL DEFAULT 0,
    total       REAL    NOT NULL DEFAULT 0,
    metodo_pago TEXT    NOT NULL CHECK(metodo_pago IN ('efectivo', 'credito', 'transferencia')),
    estado      TEXT    NOT NULL DEFAULT 'completada'
                        CHECK(estado IN ('completada', 'anulada')),
    notas       TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS detalle_ventas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_id        INTEGER NOT NULL REFERENCES ventas(id)    ON DELETE CASCADE,
    producto_id     INTEGER NOT NULL REFERENCES productos(id),
    cantidad        REAL    NOT NULL,
    precio_unitario REAL    NOT NULL,
    descuento       REAL    NOT NULL DEFAULT 0,
    subtotal        REAL    NOT NULL   -- = (precio_unitario * cantidad) - descuento
);


-- ============================================================
-- MÓDULO: GASTOS
-- ============================================================

CREATE TABLE IF NOT EXISTS categorias_gasto (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS gastos (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    descripcion  TEXT    NOT NULL,
    categoria_id INTEGER NOT NULL REFERENCES categorias_gasto(id),
    monto        REAL    NOT NULL,
    metodo_pago  TEXT    NOT NULL DEFAULT 'efectivo'
                         CHECK(metodo_pago IN ('efectivo', 'transferencia', 'credito')),
    proveedor_id INTEGER REFERENCES proveedores(id),  -- útil si el gasto es compra a proveedor
    usuario_id   INTEGER NOT NULL REFERENCES usuarios(id),
    comprobante  TEXT,   -- número de factura o recibo
    notas        TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);


-- ============================================================
-- MÓDULO: CUENTAS POR COBRAR
-- ============================================================

CREATE TABLE IF NOT EXISTS cuentas_por_cobrar (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id        INTEGER NOT NULL REFERENCES clientes(id),
    venta_id          INTEGER REFERENCES ventas(id),  -- origen si viene de una venta a crédito
    descripcion       TEXT    NOT NULL,
    monto_total       REAL    NOT NULL,
    monto_pagado      REAL    NOT NULL DEFAULT 0,
    saldo_pendiente   REAL    NOT NULL,  -- se recalcula al registrar cada pago
    fecha_credito     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    fecha_vencimiento TEXT,
    estado            TEXT    NOT NULL DEFAULT 'pendiente'
                              CHECK(estado IN ('pendiente', 'parcial', 'pagado')),
    usuario_id        INTEGER NOT NULL REFERENCES usuarios(id),
    notas             TEXT,
    created_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS pagos_cuentas_cobrar (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    cuenta_id   INTEGER NOT NULL REFERENCES cuentas_por_cobrar(id),
    fecha_pago  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    monto       REAL    NOT NULL,
    metodo_pago TEXT    NOT NULL DEFAULT 'efectivo'
                        CHECK(metodo_pago IN ('efectivo', 'transferencia')),
    notas       TEXT,
    usuario_id  INTEGER NOT NULL REFERENCES usuarios(id),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);


-- ============================================================
-- ÍNDICES para mejorar velocidad de consultas frecuentes
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_productos_categoria   ON productos(categoria_id);
CREATE INDEX IF NOT EXISTS idx_productos_activo       ON productos(activo);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha           ON ventas(fecha);
CREATE INDEX IF NOT EXISTS idx_ventas_cliente         ON ventas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_detalle_venta          ON detalle_ventas(venta_id);
CREATE INDEX IF NOT EXISTS idx_movimientos_producto   ON movimientos_inventario(producto_id);
CREATE INDEX IF NOT EXISTS idx_movimientos_fecha      ON movimientos_inventario(fecha);
CREATE INDEX IF NOT EXISTS idx_gastos_fecha           ON gastos(fecha);
CREATE INDEX IF NOT EXISTS idx_cxc_cliente            ON cuentas_por_cobrar(cliente_id);
CREATE INDEX IF NOT EXISTS idx_cxc_estado             ON cuentas_por_cobrar(estado);
CREATE INDEX IF NOT EXISTS idx_pagos_cuenta           ON pagos_cuentas_cobrar(cuenta_id);


-- ============================================================
-- DATOS INICIALES
-- ============================================================

-- Categorías de gasto predeterminadas
INSERT OR IGNORE INTO categorias_gasto (nombre) VALUES
    ('Energía eléctrica'),
    ('Agua'),
    ('Alquiler'),
    ('Transporte'),
    ('Salarios'),
    ('Compra de mercadería'),
    ('Mantenimiento'),
    ('Publicidad'),
    ('Otros');

-- Categorías de producto de ejemplo
INSERT OR IGNORE INTO categorias (nombre) VALUES
    ('Herramientas manuales'),
    ('Herramientas eléctricas'),
    ('Plomería'),
    ('Electricidad'),
    ('Pintura'),
    ('Materiales de construcción'),
    ('Fijaciones y tornillería'),
    ('Seguridad industrial');

-- Usuario administrador inicial
-- IMPORTANTE: el backend reemplazará este hash al primer inicio
INSERT OR IGNORE INTO usuarios (nombre, username, password_hash, rol)
VALUES ('Administrador', 'admin', 'PENDIENTE_HASH', 'admin');
