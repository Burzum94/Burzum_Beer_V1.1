"""Pruebas de pedidos enviados desde el carrito del cliente."""

from __future__ import annotations

from app import crud


def test_cliente_envia_pedido_y_se_descuenta_stock(client, db_session):
    resp = client.post(
        "/api/pedidos-cliente",
        json={
            "items": [
                {"id_producto": 1, "cantidad": 1000},
                {"id_producto": 4, "cantidad": 2},
            ],
            "nombre_cliente": "Ana",
            "id_mesa": 2,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["codigo"] == "PC-0001"
    assert data["estado"] == "pendiente"
    assert data["total"] == 66.0
    assert len(data["items"]) == 2

    assert crud.obtener_producto(db_session, 1).stock == 49000.0
    assert crud.obtener_producto(db_session, 4).stock == 18.0

    # Consulta pública por código.
    consulta = client.get(f"/api/pedidos-cliente/{data['codigo']}")
    assert consulta.status_code == 200
    assert consulta.json()["estado"] == "pendiente"


def test_stock_insuficiente_sin_revelar_cantidad(client, db_session):
    resp = client.post(
        "/api/pedidos-cliente",
        json={"items": [{"id_producto": 1, "cantidad": 999999}]},
    )
    assert resp.status_code == 400
    detail = resp.json()["detail"]
    assert detail == "No hay suficiente stock para 'Spitfire'."
    assert "50000" not in detail
    assert crud.obtener_producto(db_session, 1).stock == 50000.0


def test_atomicidad_si_un_item_falla_no_se_descuenta_nada(client, db_session):
    resp = client.post(
        "/api/pedidos-cliente",
        json={
            "items": [
                {"id_producto": 1, "cantidad": 500},
                {"id_producto": 4, "cantidad": 999},
            ]
        },
    )
    assert resp.status_code == 400
    assert "Alitas" in resp.json()["detail"]
    assert crud.obtener_producto(db_session, 1).stock == 50000.0
    assert crud.obtener_producto(db_session, 4).stock == 20.0


def test_mesero_gestiona_cola_y_cancelar_devuelve_stock(client, db_session, mesero_headers):
    creado = client.post(
        "/api/pedidos-cliente",
        json={"items": [{"id_producto": 1, "cantidad": 1000}]},
    ).json()
    pid = creado["id_pedido_cliente"]
    assert crud.obtener_producto(db_session, 1).stock == 49000.0

    cola = client.get("/api/pedidos-cliente", headers=mesero_headers)
    assert cola.status_code == 200
    assert len(cola.json()) == 1

    resp = client.patch(
        f"/api/pedidos-cliente/{pid}/estado",
        json={"estado": "en_preparacion"},
        headers=mesero_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == "en_preparacion"

    resp = client.patch(
        f"/api/pedidos-cliente/{pid}/estado",
        json={"estado": "entregado"},
        headers=mesero_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == "entregado"

    # Transición inválida desde entregado.
    resp = client.patch(
        f"/api/pedidos-cliente/{pid}/estado",
        json={"estado": "cancelado"},
        headers=mesero_headers,
    )
    assert resp.status_code == 400

    # Cancelar un pedido pendiente devuelve el stock.
    creado2 = client.post(
        "/api/pedidos-cliente",
        json={"items": [{"id_producto": 2, "cantidad": 500}]},
    ).json()
    assert crud.obtener_producto(db_session, 2).stock == 29500.0
    resp = client.patch(
        f"/api/pedidos-cliente/{creado2['id_pedido_cliente']}/estado",
        json={"estado": "cancelado"},
        headers=mesero_headers,
    )
    assert resp.status_code == 200
    assert crud.obtener_producto(db_session, 2).stock == 30000.0


def test_pedido_cliente_sin_auth_no_puede_listar_cola(client):
    assert client.get("/api/pedidos-cliente").status_code == 401
