from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, clientes, cuentas_cobrar, gastos, inventario, productos, reportes, usuarios, ventas


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from inicializar_bd import inicializar
    inicializar()
    yield


app = FastAPI(
    title="Ferreteria Keilita API",
    description="Sistema de control financiero e inventario",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(productos.router)
app.include_router(clientes.router)
app.include_router(inventario.router)
app.include_router(ventas.router)
app.include_router(gastos.router)
app.include_router(cuentas_cobrar.router)
app.include_router(reportes.router)


@app.get("/", tags=["Estado"])
def ping():
    return {"estado": "activo", "sistema": "Ferreteria Keilita API", "version": "1.0.0"}
