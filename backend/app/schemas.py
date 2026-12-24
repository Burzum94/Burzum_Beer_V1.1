"""Esquemas Pydantic (validación de entrada/salida de la API)."""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


class ProductoBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    precio: float = Field(..., gt=0)
    categoria: str = Field(..., min_length=1, max_length=60)
    stock: float = Field(..., ge=0)


class ProductoCreate(ProductoBase):
    id_producto: int = Field(..., gt=0)


class ProductoSchema(ProductoBase):
    """Producto con stock: solo para personal autenticado."""

    id_producto: int

    model_config = ConfigDict(from_attributes=True)


class ProductoPublicoSchema(BaseModel):
    """Catálogo público: nunca expone cifras de stock."""

    id_producto: int
    nombre: str
    precio: float
    categoria: str

    model_config = ConfigDict(from_attributes=True)


class StockItem(BaseModel):
    """Consulta de stock para mesero (cola) y admin (inventario)."""

    id_producto: int
    nombre: str
    categoria: str
    stock: float

    model_config = ConfigDict(from_attributes=True)


class ReponerStockRequest(BaseModel):
    cantidad: float = Field(..., gt=0, description="Cantidad a sumar al stock")


# ---------------------------------------------------------------------------
# Mesas
# ---------------------------------------------------------------------------


class MesaSchema(BaseModel):
    id_mesa: int
    capacidad: int
    ocupada: bool

    model_config = ConfigDict(from_attributes=True)


class MesaCreate(BaseModel):
    id_mesa: int = Field(..., gt=0)
    capacidad: int = Field(..., gt=0)


# ---------------------------------------------------------------------------
# Pedidos en mesa (comandas del personal)
# ---------------------------------------------------------------------------


class PedidoCreate(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad: float = Field(..., gt=0)


class PedidoResponse(BaseModel):
    id_pedido: int
    id_mesa: int
    id_producto: int
    nombre_producto: str
    cantidad: float
    subtotal: float

    model_config = ConfigDict(from_attributes=True)


class PedidoConMesaResponse(BaseModel):
    mensaje: str
    pedido: PedidoResponse
    stock_restante: float


class LiberarMesaResponse(BaseModel):
    id_mesa: int
    total: float
    consumos: List[PedidoResponse]
    mensaje: str


# ---------------------------------------------------------------------------
# Pedidos enviados desde el carrito del cliente
# ---------------------------------------------------------------------------


class PedidoClienteItemCreate(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad: float = Field(..., gt=0)


class PedidoClienteCreate(BaseModel):
    items: List[PedidoClienteItemCreate] = Field(..., min_length=1)
    id_mesa: Optional[int] = Field(default=None, gt=0)
    nombre_cliente: Optional[str] = Field(default=None, max_length=120)
    notas: Optional[str] = Field(default=None, max_length=300)


class PedidoClienteItemResponse(BaseModel):
    id_producto: int
    nombre_producto: str
    cantidad: float
    precio_unitario: float
    subtotal: float

    model_config = ConfigDict(from_attributes=True)


class PedidoClienteResponse(BaseModel):
    id_pedido_cliente: int
    codigo: str
    id_mesa: Optional[int]
    nombre_cliente: Optional[str]
    notas: Optional[str]
    estado: str
    total: float
    creado_en: Optional[datetime]
    resuelto_en: Optional[datetime]
    items: List[PedidoClienteItemResponse]

    model_config = ConfigDict(from_attributes=True)


class PedidoClienteEstadoUpdate(BaseModel):
    estado: Literal["en_preparacion", "entregado", "cancelado"]


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------


class ReservaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    telefono: str = Field(..., min_length=5, max_length=40)
    fecha: str = Field(..., min_length=4, max_length=20)
    hora: str = Field(..., min_length=3, max_length=20)
    personas: int = Field(..., gt=0, le=50)
    notas: Optional[str] = Field(default=None, max_length=300)
    id_mesa: Optional[int] = Field(default=None, gt=0)


class ReservaEstadoUpdate(BaseModel):
    estado: Literal["aceptada", "rechazada"]
    motivo: Optional[str] = Field(default=None, max_length=300)


class ReservaResponse(ReservaCreate):
    id_reserva: int
    codigo: Optional[str] = None
    estado: str
    motivo_rechazo: Optional[str] = None
    creado_en: Optional[datetime] = None
    resuelto_en: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Autenticación y usuarios
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=60)
    password: str = Field(..., min_length=1, max_length=200)


class UsuarioResponse(BaseModel):
    id_usuario: int
    username: str
    rol: str
    activo: bool
    creado_en: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    usuario: UsuarioResponse


class UsuarioCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=6, max_length=200)
    rol: Literal["mesero", "admin"] = "mesero"


# ---------------------------------------------------------------------------
# Genéricos
# ---------------------------------------------------------------------------


class MensajeResponse(BaseModel):
    mensaje: str
