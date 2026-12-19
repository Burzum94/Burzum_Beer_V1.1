"""Aplicación FastAPI: API RESTful de Burzum Beer."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import crud, models_db, schemas
from .database import Base, SessionLocal, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea tablas y carga datos semilla al iniciar la aplicación."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        crud.seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Burzum Beer API",
    description="API RESTful para la gestión de inventario, mesas y reservas.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: permite que el frontend (incl. localhost:5500 / Live Server) consuma la API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


def get_db():
    """Dependencia que provee una sesión de BD por petición."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Salud
# ---------------------------------------------------------------------------


@app.get("/", tags=["salud"])
def root() -> dict:
    return {"mensaje": "Burzum Beer API operativa"}


@app.get("/health", tags=["salud"])
def health() -> dict:
    """Endpoint de verificación rápida del servicio."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


@app.get("/api/productos", response_model=List[schemas.ProductoSchema], tags=["productos"])
def listar_productos(db: Session = Depends(get_db)):
    """Lista todos los productos en bodega."""
    return crud.listar_productos(db)


@app.get("/api/productos/{producto_id}", response_model=schemas.ProductoSchema, tags=["productos"])
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    """Obtiene el detalle de un producto."""
    producto = crud.obtener_producto(db, producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail=f"No existe ningún producto con ID {producto_id}.")
    return producto


@app.post("/api/productos/{producto_id}/reponer", response_model=schemas.ProductoSchema, tags=["productos"])
def reponer_stock(
    producto_id: int,
    payload: schemas.ReponerStockRequest,
    db: Session = Depends(get_db),
):
    """Suma stock a un producto existente."""
    try:
        return crud.reponer_stock(db, producto_id, payload.cantidad)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Mesas
# ---------------------------------------------------------------------------


@app.get("/api/mesas", response_model=List[schemas.MesaSchema], tags=["mesas"])
def listar_mesas(db: Session = Depends(get_db)):
    """Lista todas las mesas y su estado."""
    return crud.listar_mesas(db)


@app.get("/api/mesas/libres", response_model=List[schemas.MesaSchema], tags=["mesas"])
def listar_mesas_libres(db: Session = Depends(get_db)):
    """Lista solo las mesas disponibles."""
    return crud.listar_mesas_libres(db)


@app.post("/api/mesas/{mesa_id}/ocupar", response_model=schemas.MesaSchema, tags=["mesas"])
def ocupar_mesa(mesa_id: int, db: Session = Depends(get_db)):
    """Marca una mesa como ocupada."""
    try:
        return crud.ocupar_mesa(db, mesa_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/api/mesas/{mesa_id}/pedidos",
    response_model=schemas.PedidoConMesaResponse,
    status_code=201,
    tags=["mesas"],
)
def agregar_pedido(
    mesa_id: int,
    pedido: schemas.PedidoCreate,
    db: Session = Depends(get_db),
):
    """Agrega un pedido a una mesa ocupada, descontando stock."""
    try:
        nuevo_pedido, stock_restante = crud.agregar_pedido_a_mesa(db, mesa_id, pedido)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return schemas.PedidoConMesaResponse(
        mensaje="Pedido registrado correctamente.",
        pedido=schemas.PedidoResponse.model_validate(nuevo_pedido),
        stock_restante=stock_restante,
    )


@app.post("/api/mesas/{mesa_id}/liberar", response_model=schemas.LiberarMesaResponse, tags=["mesas"])
def liberar_mesa(mesa_id: int, db: Session = Depends(get_db)):
    """Calcula el total, limpia la comanda y libera la mesa."""
    try:
        mesa, consumos, total = crud.liberar_mesa(db, mesa_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return schemas.LiberarMesaResponse(
        id_mesa=mesa.id_mesa,
        total=total,
        consumos=[schemas.PedidoResponse.model_validate(c) for c in consumos],
        mensaje=f"Mesa {mesa.id_mesa} liberada. Total: ${total:.2f}",
    )


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------


@app.post(
    "/api/reservas",
    response_model=schemas.ReservaResponse,
    status_code=201,
    tags=["reservas"],
)
def crear_reserva(reserva: schemas.ReservaCreate, db: Session = Depends(get_db)):
    """Registra una reserva recibida desde el formulario web."""
    return crud.crear_reserva(db, reserva)
