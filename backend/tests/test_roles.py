"""Pruebas de control de acceso por rol (cliente / mesero / admin)."""

from __future__ import annotations


def test_catalogo_publico_no_expone_stock(client):
    resp = client.get("/api/productos")
    assert resp.status_code == 200
    assert all("stock" not in p for p in resp.json())

    resp = client.get("/api/productos/1")
    assert resp.status_code == 200
    assert "stock" not in resp.json()


def test_stock_solo_para_personal(client, admin_headers, mesero_headers):
    assert client.get("/api/stock").status_code == 401
    resp_mesero = client.get("/api/stock", headers=mesero_headers)
    assert resp_mesero.status_code == 200
    assert resp_mesero.json()[0]["stock"] == 50000.0
    assert client.get("/api/stock", headers=admin_headers).status_code == 200


def test_reponer_stock_solo_admin(client, admin_headers, mesero_headers):
    payload = {"cantidad": 10}
    assert client.post("/api/productos/1/reponer", json=payload).status_code == 401
    assert client.post("/api/productos/1/reponer", json=payload, headers=mesero_headers).status_code == 403
    resp = client.post("/api/productos/1/reponer", json=payload, headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["stock"] == 50010.0


def test_mesero_ciclo_completo_de_mesa(client, mesero_headers):
    assert client.post("/api/mesas/1/ocupar", headers=mesero_headers).status_code == 200
    resp = client.post(
        "/api/mesas/1/pedidos",
        json={"id_producto": 4, "cantidad": 2},
        headers=mesero_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["stock_restante"] == 18.0
    resp = client.post("/api/mesas/1/liberar", headers=mesero_headers)
    assert resp.status_code == 200
    assert resp.json()["total"] == 36.0


def test_cliente_no_puede_reservar_ni_enviar_pedido_con_token_de_staff(
    client, mesero_headers, admin_headers
):
    reserva = {
        "nombre": "Ana",
        "telefono": "3001112222",
        "fecha": "2026-12-24",
        "hora": "20:00",
        "personas": 2,
    }
    pedido = {"items": [{"id_producto": 1, "cantidad": 100}]}
    for headers in (mesero_headers, admin_headers):
        assert client.post("/api/reservas", json=reserva, headers=headers).status_code == 403
        assert client.post("/api/pedidos-cliente", json=pedido, headers=headers).status_code == 403
