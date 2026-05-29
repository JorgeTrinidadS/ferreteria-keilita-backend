"""
Crea las tablas y carga los datos iniciales.
Se ejecuta automaticamente al iniciar el servidor y es seguro correrlo multiples veces.
"""
from auth import hash_password
from database import SessionLocal, engine
import models


def inicializar():
    models.Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_categorias_gasto(db)
        _seed_categorias_producto(db)
        _seed_admin(db)
        db.commit()
    finally:
        db.close()


def _seed_categorias_gasto(db):
    nombres = [
        "Energia electrica", "Agua", "Alquiler", "Transporte",
        "Salarios", "Compra de mercaderia", "Mantenimiento", "Publicidad", "Otros",
    ]
    for nombre in nombres:
        if not db.query(models.CategoriaGasto).filter_by(nombre=nombre).first():
            db.add(models.CategoriaGasto(nombre=nombre))


def _seed_categorias_producto(db):
    nombres = [
        "Herramientas manuales", "Herramientas electricas", "Plomeria",
        "Electricidad", "Pintura", "Materiales de construccion",
        "Fijaciones y tornilleria", "Seguridad industrial",
    ]
    for nombre in nombres:
        if not db.query(models.Categoria).filter_by(nombre=nombre).first():
            db.add(models.Categoria(nombre=nombre))


def _seed_admin(db):
    if not db.query(models.Usuario).filter_by(username="admin").first():
        db.add(models.Usuario(
            nombre        = "Administrador",
            username      = "admin",
            password_hash = hash_password("admin123"),
            rol           = "admin",
        ))
        print("  Usuario admin creado  ->  usuario: admin  |  contrasena: admin123")
        print("  IMPORTANTE: cambie la contrasena despues del primer inicio de sesion.")


if __name__ == "__main__":
    print("Inicializando base de datos...")
    inicializar()
    print("Listo. Archivo: ferreteria_keilita.db")
