"""Esquemas Pydantic (validación de entrada/salida de la API)."""

from __future__ import annotations

from typing import List, Optional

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
    id_producto: int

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
# Pedidos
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
# Reservas
# ---------------------------------------------------------------------------


class ReservaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    telefono: str = Field(..., min_length=5, max_length=40)
    fecha: str = Field(..., min_length=4, max_length=20)
    hora: str = Field(..., min_length=3, max_length=20)
    personas: int = Field(..., gt=0, le=50)
    notas: Optional[str] = Field(default=None, max_length=300)


class ReservaResponse(ReservaCreate):
    id_reserva: int

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Genéricos
# ---------------------------------------------------------------------------


class MensajeResponse(BaseModel):
    mensaje: str
