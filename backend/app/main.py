"""Aplicación FastAPI: API RESTful de Burzum Beer."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, status #Se agrega por petición y compatibilidad de PythonAnywhere

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from . import crud, migrate, models_db, schemas
from .auth import (
    bearer_scheme,
    obtener_usuario_actual,
    requerir_admin,
    requerir_cliente,
    requerir_personal,
)
from .database import Base, SessionLocal, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea tablas, aplica migraciones y carga datos semilla al iniciar."""
    Base.metadata.create_all(bind=engine)
    migrate.migrar_bd(engine)
    db = SessionLocal()
    try:
        crud.seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Burzum Beer API",
    description="API RESTful para gestión de inventario, mesas, pedidos y reservas.",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS: permite que el frontend (incl. localhost:5500 / Live Server) consuma la API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Salud
# ---------------------------------------------------------------------------


@app.get("/health", tags=["salud"])
def health() -> dict:
    """Endpoint de verificación rápida del servicio."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Autenticación y usuarios
# ---------------------------------------------------------------------------


@app.post("/api/auth/login", response_model=schemas.LoginResponse, tags=["auth"])
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    """Autentica usuario y contraseña del personal y devuelve un token Bearer."""
    try:
        usuario = crud.autenticar_usuario(db, payload.username, payload.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    token = crud.crear_sesion(db, usuario)
    return schemas.LoginResponse(
        token=token,
        token_type="bearer",
        usuario=schemas.UsuarioResponse.model_validate(usuario),
    )


@app.post("/api/auth/logout", response_model=schemas.MensajeResponse, tags=["auth"])
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    usuario: Optional[models_db.Usuario] = Depends(obtener_usuario_actual),
    db: Session = Depends(get_db),
):
    """Revoca la sesión actual."""
    if usuario is None or credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Debe iniciar sesión.")
    crud.revocar_sesion(db, credentials.credentials)
    return schemas.MensajeResponse(mensaje="Sesión cerrada correctamente.")


@app.get("/api/auth/me", response_model=schemas.UsuarioResponse, tags=["auth"])
def me(usuario: models_db.Usuario = Depends(requerir_personal)):
    """Devuelve el usuario autenticado."""
    return usuario


@app.get("/api/auth/usuarios", response_model=List[schemas.UsuarioResponse], tags=["auth"])
def listar_usuarios(
    _admin: models_db.Usuario = Depends(requerir_admin),
    db: Session = Depends(get_db),
):
    """Lista cuentas del personal (solo admin)."""
    return crud.listar_usuarios(db)


@app.post("/api/auth/usuarios", response_model=schemas.UsuarioResponse, status_code=201, tags=["auth"])
def crear_usuario(
    payload: schemas.UsuarioCreate,
    _admin: models_db.Usuario = Depends(requerir_admin),
    db: Session = Depends(get_db),
):
    """Crea una cuenta de mesero o admin (solo admin)."""
    try:
        return crud.crear_usuario(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


# ---------------------------------------------------------------------------
# Productos (catálogo público sin stock / stock solo para personal)
# ---------------------------------------------------------------------------


@app.get(
    "/api/productos", response_model=List[schemas.ProductoPublicoSchema], tags=["productos"]
)
def listar_productos(db: Session = Depends(get_db)):
    """Lista el catálogo público, sin cifras de stock."""
    return crud.listar_productos(db)


@app.get(
    "/api/productos/{producto_id}",
    response_model=schemas.ProductoPublicoSchema,
    tags=["productos"],
)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    """Detalle público de un producto, sin cifras de stock."""
    producto = crud.obtener_producto(db, producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail=f"No existe ningún producto con ID {producto_id}.")
    return producto


@app.get("/api/stock", response_model=List[schemas.StockItem], tags=["inventario"])
def consultar_stock(
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Consulta de stock para mesero (cola) y admin (inventario)."""
    return crud.listar_productos(db)


@app.post(
    "/api/productos/{producto_id}/reponer",
    response_model=schemas.ProductoSchema,
    tags=["inventario"],
)
def reponer_stock(
    producto_id: int,
    payload: schemas.ReponerStockRequest,
    _admin: models_db.Usuario = Depends(requerir_admin),
    db: Session = Depends(get_db),
):
    """Suma stock a un producto existente (solo admin)."""
    try:
        return crud.reponer_stock(db, producto_id, payload.cantidad)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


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


@app.post(
    "/api/mesas/{mesa_id}/ocupar",
    response_model=schemas.MesaSchema,
    tags=["mesas"],
)
def ocupar_mesa(
    mesa_id: int,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Habilita una mesa como ocupada (mesero o admin)."""
    try:
        return crud.ocupar_mesa(db, mesa_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.post(
    "/api/mesas/{mesa_id}/pedidos",
    response_model=schemas.PedidoConMesaResponse,
    status_code=201,
    tags=["mesas"],
)
def agregar_pedido(
    mesa_id: int,
    pedido: schemas.PedidoCreate,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Agrega una comanda a una mesa ocupada, descontando stock."""
    try:
        nuevo_pedido, stock_restante = crud.agregar_pedido_a_mesa(db, mesa_id, pedido)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    return schemas.PedidoConMesaResponse(
        mensaje="Pedido registrado correctamente.",
        pedido=schemas.PedidoResponse.model_validate(nuevo_pedido),
        stock_restante=stock_restante,
    )


@app.post("/api/mesas/{mesa_id}/liberar", response_model=schemas.LiberarMesaResponse, tags=["mesas"])
def liberar_mesa(
    mesa_id: int,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Calcula el total, limpia la comanda y libera la mesa."""
    try:
        mesa, consumos, total = crud.liberar_mesa(db, mesa_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    return schemas.LiberarMesaResponse(
        id_mesa=mesa.id_mesa,
        total=total,
        consumos=[schemas.PedidoResponse.model_validate(c) for c in consumos],
        mensaje=f"Mesa {mesa.id_mesa} liberada. Total: ${total:.2f}",
    )


# ---------------------------------------------------------------------------
# Pedidos del carrito del cliente
# ---------------------------------------------------------------------------


@app.post(
    "/api/pedidos-cliente",
    response_model=schemas.PedidoClienteResponse,
    status_code=201,
    tags=["pedidos-cliente"],
)
def crear_pedido_cliente(
    payload: schemas.PedidoClienteCreate,
    _cliente: None = Depends(requerir_cliente),
    db: Session = Depends(get_db),
):
    """Recibe el carrito de un cliente, valida y descuenta stock de forma atómica."""
    try:
        return crud.crear_pedido_cliente(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get(
    "/api/pedidos-cliente",
    response_model=List[schemas.PedidoClienteResponse],
    tags=["pedidos-cliente"],
)
def listar_pedidos_cliente(
    estado: Optional[str] = None,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Cola de pedidos enviados por clientes (mesero o admin)."""
    return crud.listar_pedidos_cliente(db, estado=estado)


@app.get(
    "/api/pedidos-cliente/{codigo}",
    response_model=schemas.PedidoClienteResponse,
    tags=["pedidos-cliente"],
)
def obtener_pedido_cliente(codigo: str, db: Session = Depends(get_db)):
    """Consulta pública del estado de un pedido por su código."""
    pedido = crud.obtener_pedido_cliente_por_codigo(db, codigo)
    if pedido is None:
        raise HTTPException(status_code=404, detail="No existe ese pedido.")
    return pedido


@app.patch(
    "/api/pedidos-cliente/{pedido_id}/estado",
    response_model=schemas.PedidoClienteResponse,
    tags=["pedidos-cliente"],
)
def cambiar_estado_pedido_cliente(
    pedido_id: int,
    payload: schemas.PedidoClienteEstadoUpdate,
    personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Toma, entrega o cancela un pedido de cliente (cancelar devuelve stock)."""
    try:
        return crud.actualizar_estado_pedido_cliente(
            db, pedido_id, payload.estado, id_usuario=personal.id_usuario
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------


@app.post("/api/reservas", response_model=schemas.ReservaResponse, status_code=201, tags=["reservas"])
def crear_reserva(
    reserva: schemas.ReservaCreate,
    _cliente: None = Depends(requerir_cliente),
    db: Session = Depends(get_db),
):
    """Registra una reserva de cliente en estado 'pendiente'."""
    try:
        return crud.crear_reserva(db, reserva)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/reservas", response_model=List[schemas.ReservaResponse], tags=["reservas"])
def listar_reservas(
    estado: Optional[str] = None,
    fecha: Optional[str] = None,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Lista reservas para aprobación del personal."""
    return crud.listar_reservas(db, estado=estado, fecha=fecha)


@app.get("/api/reservas/{codigo}", response_model=schemas.ReservaResponse, tags=["reservas"])
def obtener_reserva(codigo: str, db: Session = Depends(get_db)):
    """Consulta pública del estado de una reserva por su código."""
    reserva = crud.obtener_reserva_por_codigo(db, codigo)
    if reserva is None:
        raise HTTPException(status_code=404, detail="No existe esa reserva.")
    return reserva


@app.patch(
    "/api/reservas/{reserva_id}/estado",
    response_model=schemas.ReservaResponse,
    tags=["reservas"],
)
def actualizar_estado_reserva(
    reserva_id: int,
    payload: schemas.ReservaEstadoUpdate,
    _personal: models_db.Usuario = Depends(requerir_personal),
    db: Session = Depends(get_db),
):
    """Aprueba o rechaza una reserva pendiente (mesero o admin)."""
    try:
        return crud.actualizar_estado_reserva(
            db, reserva_id, payload.estado, motivo=payload.motivo
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# Montar archivos estáticos del frontend al final de todo (para que no tape las rutas de /api)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_frontend_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("redoc") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="No encontrado")
        file_path = FRONTEND_DIR / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))
