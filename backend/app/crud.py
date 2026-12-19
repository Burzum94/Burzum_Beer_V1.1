"""Operaciones de acceso a datos (CRUD / lógica de negocio sobre BD)."""

from __future__ import annotations

from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models_db, schemas

from sqlalchemy import func

# ---------------------------------------------------------------------------
# Datos semilla
# ---------------------------------------------------------------------------

PRODUCTOS_SEMILLA = [
    {
        "id_producto": 1,
        "nombre": "Spitfire",
        "precio": 0.03,
        "categoria": "Cerveza_Artesanal",
        "stock": 50000.0,
    },
    {
        "id_producto": 2,
        "nombre": "B-17 Heavy Stout",
        "precio": 0.035,
        "categoria": "Cerveza_Artesanal",
        "stock": 30000.0,
    },
    {
        "id_producto": 3,
        "nombre": "P-51 Mustang",
        "precio": 0.04,
        "categoria": "Cerveza_Artesanal",
        "stock": 20000.0,
    },
    {
        "id_producto": 4,
        "nombre": "Alitas del Comando (8 pcs)",
        "precio": 18.0,
        "categoria": "Comida",
        "stock": 20.0,
    },
    {
        "id_producto": 5,
        "nombre": "Hamburguesa Taskita",
        "precio": 22.0,
        "categoria": "Comida",
        "stock": 15.0,
    },
]

MESAS_SEMILLA = [
    {"id_mesa": 1, "capacidad": 4, "ocupada": False},
    {"id_mesa": 2, "capacidad": 2, "ocupada": False},
    {"id_mesa": 3, "capacidad": 6, "ocupada": False},
    {"id_mesa": 4, "capacidad": 4, "ocupada": False},
]


def _count(db: Session, model) -> int:
    """Retorna el número de filas de una tabla."""
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def seed_database(db: Session) -> None:
    """Carga productos y mesas iniciales solo si las tablas están vacías."""
    if _count(db, models_db.Producto) == 0:
        for data in PRODUCTOS_SEMILLA:
            db.add(models_db.Producto(**data))
        db.commit()

    if _count(db, models_db.Mesa) == 0:
        for data in MESAS_SEMILLA:
            db.add(models_db.Mesa(**data))
        db.commit()


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


def listar_productos(db: Session) -> List[models_db.Producto]:
    return list(db.scalars(select(models_db.Producto).order_by(models_db.Producto.id_producto)).all())


def obtener_producto(db: Session, producto_id: int) -> models_db.Producto | None:
    return db.get(models_db.Producto, producto_id)


def reponer_stock(db: Session, producto_id: int, cantidad: float) -> models_db.Producto:
    producto = obtener_producto(db, producto_id)
    if producto is None:
        raise LookupError(f"No existe ningún producto con ID {producto_id}.")
    if cantidad <= 0:
        raise ValueError("La cantidad a reponer debe ser mayor que cero.")
    producto.stock = float(producto.stock) + float(cantidad)
    db.commit()
    db.refresh(producto)
    return producto


# ---------------------------------------------------------------------------
# Mesas
# ---------------------------------------------------------------------------


def listar_mesas(db: Session) -> List[models_db.Mesa]:
    return list(db.scalars(select(models_db.Mesa).order_by(models_db.Mesa.id_mesa)).all())


def obtener_mesa(db: Session, mesa_id: int) -> models_db.Mesa | None:
    return db.get(models_db.Mesa, mesa_id)


def listar_mesas_libres(db: Session) -> List[models_db.Mesa]:
    return list(
        db.scalars(
            select(models_db.Mesa)
            .where(models_db.Mesa.ocupada.is_(False))
            .order_by(models_db.Mesa.id_mesa)
        ).all()
    )


def ocupar_mesa(db: Session, mesa_id: int) -> models_db.Mesa:
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} ya está ocupada.")
    mesa.ocupada = True
    db.commit()
    db.refresh(mesa)
    return mesa


def agregar_pedido_a_mesa(
    db: Session, mesa_id: int, pedido: schemas.PedidoCreate
) -> tuple[models_db.PedidoMesa, float]:
    """Valida mesa/producto/stock, descuenta stock y registra el pedido.

    Retorna (pedido_creado, stock_restante).
    """
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if not mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} está libre. Debe ocuparla antes de agregar pedidos.")

    producto = obtener_producto(db, pedido.id_producto)
    if producto is None:
        raise LookupError(f"No existe ningún producto con ID {pedido.id_producto}.")

    cantidad = float(pedido.cantidad)
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")
    if float(producto.stock) < cantidad:
        raise ValueError(
            f"Stock insuficiente para '{producto.nombre}'. "
            f"Disponible: {producto.stock}, solicitado: {cantidad}."
        )

    # Descuento de stock y registro del pedido en la misma transacción.
    producto.stock = float(producto.stock) - cantidad
    subtotal = float(producto.precio) * cantidad
    nuevo_pedido = models_db.PedidoMesa(
        id_mesa=mesa.id_mesa,
        id_producto=producto.id_producto,
        nombre_producto=producto.nombre,
        cantidad=cantidad,
        subtotal=subtotal,
    )
    db.add(nuevo_pedido)
    db.commit()
    db.refresh(nuevo_pedido)
    db.refresh(producto)
    return nuevo_pedido, float(producto.stock)


def liberar_mesa(db: Session, mesa_id: int) -> tuple[models_db.Mesa, list[models_db.PedidoMesa], float]:
    """Calcula total, limpia la comanda y libera la mesa.

    Retorna (mesa, consumos, total).
    """
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if not mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} ya está libre.")

    consumos = list(
        db.scalars(
            select(models_db.PedidoMesa).where(models_db.PedidoMesa.id_mesa == mesa_id)
        ).all()
    )
    total = sum(float(item.subtotal) for item in consumos)

    # Eliminar comanda activa y liberar mesa.
    for item in consumos:
        db.delete(item)
    mesa.ocupada = False
    db.commit()
    db.refresh(mesa)
    return mesa, consumos, float(total)


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------


def crear_reserva(db: Session, data: schemas.ReservaCreate) -> models_db.Reserva:
    reserva = models_db.Reserva(**data.model_dump())
    db.add(reserva)
    db.commit()
    db.refresh(reserva)
    return reserva
