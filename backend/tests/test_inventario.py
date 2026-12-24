"""Pruebas de lógica de inventario (CRUD)."""

from __future__ import annotations

from app import crud, schemas


def test_descuento_stock_al_hacer_pedido(db_session):
    """Al pedir 1000 ml de un producto con 50000 ml, quedan 49000 ml."""
    producto = crud.obtener_producto(db_session, 1)
    assert producto is not None
    assert producto.stock == 50000.0

    # Ocupar mesa antes de pedir.
    crud.ocupar_mesa(db_session, 1)

    pedido, stock_restante = crud.agregar_pedido_a_mesa(
        db_session,
        mesa_id=1,
        pedido=schemas.PedidoCreate(id_producto=1, cantidad=1000),
    )

    assert pedido.subtotal == 30.0  # 0.03 * 1000
    assert stock_restante == 49000.0

    producto_actualizado = crud.obtener_producto(db_session, 1)
    assert producto_actualizado.stock == 49000.0


def test_rechazo_por_stock_insuficiente(db_session):
    """Pedir más stock del disponible debe lanzar ValueError."""
    crud.ocupar_mesa(db_session, 1)

    try:
        crud.agregar_pedido_a_mesa(
            db_session,
            mesa_id=1,
            pedido=schemas.PedidoCreate(id_producto=1, cantidad=999999),
        )
        assert False, "Se esperaba ValueError por stock insuficiente"
    except ValueError as exc:
        assert "No hay suficiente stock" in str(exc)
        assert "50000" not in str(exc)

    # El stock no debe haberse modificado.
    producto = crud.obtener_producto(db_session, 1)
    assert producto.stock == 50000.0


def test_reponer_stock(db_session):
    """Reponer stock suma la cantidad indicada."""
    producto = crud.reponer_stock(db_session, 4, 5)
    assert producto.stock == 25.0  # 20 + 5
