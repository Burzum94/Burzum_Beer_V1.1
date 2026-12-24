"""Capa de compatibilidad del prototipo CLI.

Este módulo mantiene la interfaz original (GestorInventario / GestorMesas)
pero delega toda la persistencia al backend SQLAlchemy (SQLite), de modo que
el CLI y la API compartan la misma base de datos.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List

# Permite ejecutar `python main.py` desde la raíz del proyecto.
ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import crud, migrate, schemas  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from entidades import Mesa, Producto  # noqa: E402


def _asegurar_bd() -> None:
    """Crea tablas, aplica migraciones y carga semilla si hace falta."""
    Base.metadata.create_all(bind=engine)
    migrate.migrar_bd(engine)
    db = SessionLocal()
    try:
        crud.seed_database(db)
    finally:
        db.close()


def _producto_desde_orm(p) -> Producto:
    return Producto(
        id_producto=p.id_producto,
        nombre=p.nombre,
        precio=p.precio,
        categoria=p.categoria,
        stock=p.stock,
    )


class GestorInventario:
    """Gestor de inventario (compatibilidad CLI) respaldado por SQLite."""

    def __init__(self) -> None:
        _asegurar_bd()

    def cargar_datos_iniciales(self) -> None:
        """La semilla se carga automáticamente; se mantiene por compatibilidad."""
        _asegurar_bd()

    def agregar_producto(self, producto: Producto) -> None:
        db = SessionLocal()
        try:
            existente = crud.obtener_producto(db, producto.id_producto)
            if existente is not None:
                raise ValueError(f"El producto con ID {producto.id_producto} ya existe.")
            from app.models_db import Producto as ProductoORM

            db.add(
                ProductoORM(
                    id_producto=producto.id_producto,
                    nombre=producto.nombre,
                    precio=producto.precio,
                    categoria=producto.categoria,
                    stock=producto.stock,
                )
            )
            db.commit()
        finally:
            db.close()

    def buscar_producto(self, id_producto: int) -> Producto:
        db = SessionLocal()
        try:
            producto = crud.obtener_producto(db, id_producto)
            if producto is None:
                raise ValueError(f"No existe ningún producto con ID {id_producto}.")
            return _producto_desde_orm(producto)
        finally:
            db.close()

    def listar_productos(self) -> List[Producto]:
        db = SessionLocal()
        try:
            return [_producto_desde_orm(p) for p in crud.listar_productos(db)]
        finally:
            db.close()

    def reponer_stock(self, id_producto: int, cantidad: float) -> None:
        db = SessionLocal()
        try:
            crud.reponer_stock(db, id_producto, cantidad)
        except LookupError as exc:
            raise ValueError(str(exc)) from exc
        finally:
            db.close()


class GestorMesas:
    """Gestor de mesas (compatibilidad CLI) respaldado por SQLite."""

    def __init__(self) -> None:
        _asegurar_bd()

    def cargar_datos_iniciales(self) -> None:
        """La semilla se carga automáticamente; se mantiene por compatibilidad."""
        _asegurar_bd()

    def agregar_mesa(self, mesa: Mesa) -> None:
        db = SessionLocal()
        try:
            existente = crud.obtener_mesa(db, mesa.id_mesa)
            if existente is not None:
                raise ValueError(f"La mesa con ID {mesa.id_mesa} ya existe.")
            from app.models_db import Mesa as MesaORM

            db.add(MesaORM(id_mesa=mesa.id_mesa, capacidad=mesa.capacidad, ocupada=mesa.ocupada))
            db.commit()
        finally:
            db.close()

    def buscar_mesa(self, id_mesa: int) -> Mesa:
        db = SessionLocal()
        try:
            mesa_orm = crud.obtener_mesa(db, id_mesa)
            if mesa_orm is None:
                raise ValueError(f"No existe la mesa con ID {id_mesa}.")
            mesa = Mesa(id_mesa=mesa_orm.id_mesa, capacidad=mesa_orm.capacidad)
            mesa.ocupada = bool(mesa_orm.ocupada)
            # Cargar consumos actuales desde BD.
            for pedido in mesa_orm.pedidos:
                mesa.consumo.append(
                    {
                        "id_producto": pedido.id_producto,
                        "nombre": pedido.nombre_producto,
                        "cantidad": pedido.cantidad,
                        "subtotal": pedido.subtotal,
                    }
                )
            return mesa
        finally:
            db.close()

    def listar_mesas(self) -> List[Mesa]:
        db = SessionLocal()
        try:
            mesas: List[Mesa] = []
            for m in crud.listar_mesas(db):
                mesa = Mesa(id_mesa=m.id_mesa, capacidad=m.capacidad)
                mesa.ocupada = bool(m.ocupada)
                for pedido in m.pedidos:
                    mesa.consumo.append(
                        {
                            "id_producto": pedido.id_producto,
                            "nombre": pedido.nombre_producto,
                            "cantidad": pedido.cantidad,
                            "subtotal": pedido.subtotal,
                        }
                    )
                mesas.append(mesa)
            return mesas
        finally:
            db.close()

    def ocupar_mesa(self, id_mesa: int) -> None:
        db = SessionLocal()
        try:
            crud.ocupar_mesa(db, id_mesa)
        except (LookupError, ValueError) as exc:
            raise ValueError(str(exc)) from exc
        finally:
            db.close()

    def obtener_mesas_libres(self) -> List[Mesa]:
        return [m for m in self.listar_mesas() if not m.ocupada]

    def obtener_mesas_ocupadas(self) -> List[Mesa]:
        return [m for m in self.listar_mesas() if m.ocupada]

    def agregar_pedido_a_mesa(self, id_mesa: int, producto: Producto, cantidad: float) -> None:
        db = SessionLocal()
        try:
            crud.agregar_pedido_a_mesa(
                db,
                id_mesa,
                schemas.PedidoCreate(id_producto=producto.id_producto, cantidad=cantidad),
            )
        except (LookupError, ValueError) as exc:
            raise ValueError(str(exc)) from exc
        finally:
            db.close()

    def liberar_mesa(self, id_mesa: int) -> float:
        db = SessionLocal()
        try:
            _mesa, _consumos, total = crud.liberar_mesa(db, id_mesa)
            return float(total)
        except (LookupError, ValueError) as exc:
            raise ValueError(str(exc)) from exc
        finally:
            db.close()


"""Nota: este módulo alinea el CLI antiguo con la capa de persistencia SQLAlchemy."""
"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""
