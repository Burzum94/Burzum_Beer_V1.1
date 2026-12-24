"""Modelos ORM de la base de datos."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _ahora() -> datetime:
    """Fecha/hora actual en UTC (naive para compatibilidad con SQLite)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Usuario(Base):
    """Usuario del personal (admin o mesero) que accede al panel."""

    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    username: Mapped[str] = mapped_column(String(60), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default="mesero")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_ahora)

    sesiones: Mapped[List["Sesion"]] = relationship(
        "Sesion", back_populates="usuario", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Usuario {self.id_usuario} {self.username} rol={self.rol}>"


class Sesion(Base):
    """Token de sesión activo (se almacena hasheado, nunca en texto plano)."""

    __tablename__ = "sesiones"

    id_sesion: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    id_usuario: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), nullable=False, index=True
    )
    expira_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_ahora)

    usuario: Mapped[Usuario] = relationship("Usuario", back_populates="sesiones")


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
    """Reserva recibida desde el formulario web (requiere aprobación del personal)."""

    __tablename__ = "reservas"

    id_reserva: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    codigo: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    telefono: Mapped[str] = mapped_column(String(40), nullable=False)
    fecha: Mapped[str] = mapped_column(String(20), nullable=False)
    hora: Mapped[str] = mapped_column(String(20), nullable=False)
    personas: Mapped[int] = mapped_column(Integer, nullable=False)
    notas: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    id_mesa: Mapped[Optional[int]] = mapped_column(
        ForeignKey("mesas.id_mesa"), nullable=True, index=True
    )
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")
    motivo_rechazo: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    creado_en: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, default=_ahora)
    resuelto_en: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class PedidoCliente(Base):
    """Pedido enviado desde el carrito de un cliente."""

    __tablename__ = "pedidos_cliente"

    id_pedido_cliente: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    codigo: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    id_mesa: Mapped[Optional[int]] = mapped_column(
        ForeignKey("mesas.id_mesa"), nullable=True, index=True
    )
    nombre_cliente: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notas: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="pendiente")
    total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    creado_en: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, default=_ahora)
    resuelto_en: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    id_usuario_atencion: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id_usuario"), nullable=True
    )

    items: Mapped[List["PedidoClienteItem"]] = relationship(
        "PedidoClienteItem", back_populates="pedido", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<PedidoCliente {self.codigo} estado={self.estado} total={self.total}>"


class PedidoClienteItem(Base):
    """Línea de producto de un pedido enviado desde el carrito."""

    __tablename__ = "pedidos_cliente_items"

    id_item: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )
    id_pedido_cliente: Mapped[int] = mapped_column(
        ForeignKey("pedidos_cliente.id_pedido_cliente", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_producto: Mapped[int] = mapped_column(
        ForeignKey("productos.id_producto"), nullable=False, index=True
    )
    nombre_producto: Mapped[str] = mapped_column(String(120), nullable=False)
    cantidad: Mapped[float] = mapped_column(Float, nullable=False)
    precio_unitario: Mapped[float] = mapped_column(Float, nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)

    pedido: Mapped[PedidoCliente] = relationship("PedidoCliente", back_populates="items")
