"""Pruebas de lógica de mesas (CRUD)."""

from __future__ import annotations

import pytest

from app import crud, schemas


def test_rechazo_pedido_en_mesa_libre(db_session):
    """No se puede pedir en una mesa que no está ocupada."""
    with pytest.raises(ValueError) as exc:
        crud.agregar_pedido_a_mesa(
            db_session,
            mesa_id=2,  # libre por defecto
            pedido=schemas.PedidoCreate(id_producto=1, cantidad=500),
        )
    assert "Debe ocuparla" in str(exc.value)


def test_flujo_ocupar_pedir_liberar(db_session):
    """Apertura, consumo y liberación calculan el total exacto."""
    crud.ocupar_mesa(db_session, 1)

    crud.agregar_pedido_a_mesa(
        db_session, mesa_id=1, pedido=schemas.PedidoCreate(id_producto=1, cantidad=1000)
    )  # 0.03 * 1000 = 30.0
    crud.agregar_pedido_a_mesa(
        db_session, mesa_id=1, pedido=schemas.PedidoCreate(id_producto=4, cantidad=2)
    )  # 18.0 * 2 = 36.0

    mesa, consumos, total = crud.liberar_mesa(db_session, 1)

    assert mesa.ocupada is False
    assert len(consumos) == 2
    assert total == 66.0

    # La comanda queda limpia y la mesa puede ocuparse de nuevo.
    mesa_refrescada = crud.obtener_mesa(db_session, 1)
    assert mesa_refrescada.ocupada is False
    assert mesa_refrescada.pedidos == []


def test_no_liberar_mesa_libre(db_session):
    """Liberar una mesa ya libre debe fallar."""
    with pytest.raises(ValueError):
        crud.liberar_mesa(db_session, 3)
