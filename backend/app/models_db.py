"""Modelos ORM de la base de datos."""

from __future__ import annotations

from typing import List

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Producto(Base):
    """Producto del inventario (cervezas o comida)."""

    __tablename__ = "productos"

    id_producto: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    precio: Mapped[float] = mapped_column(Float, nullable=False)
    categoria: Mapped[str] = mapped_column(String(60), nullable=False)
    # Stock en ml para cervezas o unidades para comida.
    stock: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    pedidos: Mapped[List["PedidoMesa"]] = relationship(
        "PedidoMesa",
        back_populates="producto",
    )

    def __repr__(self) -> str:
        return f"<Producto {self.id_producto} {self.nombre} stock={self.stock}>"


class Mesa(Base):
    """Mesa del local."""

    __tablename__ = "mesas"

    id_mesa: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    capacidad: Mapped[int] = mapped_column(Integer, nullable=False)
    ocupada: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    pedidos: Mapped[List["PedidoMesa"]] = relationship(
        "PedidoMesa",
        back_populates="mesa",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        estado = "ocupada" if self.ocupada else "libre"
        return f"<Mesa {self.id_mesa} {estado}>"


class PedidoMesa(Base):
    """Ítem de consumo asociado a una mesa."""

    __tablename__ = "pedidos_mesa"

    id_pedido: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    id_mesa: Mapped[int] = mapped_column(
        ForeignKey("mesas.id_mesa", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_producto: Mapped[int] = mapped_column(
        ForeignKey("productos.id_producto"),
        nullable=False,
        index=True,
    )
    nombre_producto: Mapped[str] = mapped_column(String(120), nullable=False)
    cantidad: Mapped[float] = mapped_column(Float, nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)

    mesa: Mapped[Mesa] = relationship("Mesa", back_populates="pedidos")
    producto: Mapped[Producto] = relationship("Producto", back_populates="pedidos")

    def __repr__(self) -> str:
        return (
            f"<PedidoMesa {self.id_pedido} mesa={self.id_mesa} "
            f"producto={self.id_producto} cant={self.cantidad}>"
        )


class Reserva(Base):
    """Reserva recibida desde el formulario web."""

    __tablename__ = "reservas"

    id_reserva: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    telefono: Mapped[str] = mapped_column(String(40), nullable=False)
    fecha: Mapped[str] = mapped_column(String(20), nullable=False)
    hora: Mapped[str] = mapped_column(String(20), nullable=False)
    personas: Mapped[int] = mapped_column(Integer, nullable=False)
    notas: Mapped[str | None] = mapped_column(String(300), nullable=True)
