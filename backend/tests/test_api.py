"""Pruebas end-to-end de la API con TestClient.""" 

from __future__ import annotations


def test_listar_productos(client):
    resp = client.get("/api/productos")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 5
    assert data[0]["nombre"] == "Spitfire"


def test_obtener_producto_404(client):
    resp = client.get("/api/productos/999")
    assert resp.status_code == 404


def test_flujo_mesa_end_to_end(client):
    # Ocupar
    resp = client.post("/api/mesas/1/ocupar")
    assert resp.status_code == 200
    assert resp.json()["ocupada"] is True

    # Pedir (1000 ml de Spitfire a 0.03)
    resp = client.post(
        "/api/mesas/1/pedidos",
        json={"id_producto": 1, "cantidad": 1000},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["pedido"]["subtotal"] == 30.0
    assert body["stock_restante"] == 49000.0

    # Liberar
    resp = client.post("/api/mesas/1/liberar")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 30.0
    assert body["id_mesa"] == 1


def test_pedido_en_mesa_libre_rechazado(client):
    resp = client.post(
        "/api/mesas/2/pedidos",
        json={"id_producto": 1, "cantidad": 100},
    )
    assert resp.status_code == 400
    assert "libre" in resp.json()["detail"].lower()


def test_pedido_stock_insuficiente_rechazado(client):
    client.post("/api/mesas/1/ocupar")
    resp = client.post(
        "/api/mesas/1/pedidos",
        json={"id_producto": 1, "cantidad": 999999},
    )
    assert resp.status_code == 400
    assert "insuficiente" in resp.json()["detail"].lower()


def test_reponer_stock_endpoint(client):
    resp = client.post("/api/productos/4/reponer", json={"cantidad": 5})
    assert resp.status_code == 200
    assert resp.json()["stock"] == 25.0


def test_crear_reserva(client):
    payload = {
        "nombre": "Gonzalo",
        "telefono": "3001234567",
        "fecha": "2026-12-20",
        "hora": "20:00",
        "personas": 4,
        "notas": "Cerca de la ventana",
    }
    resp = client.post("/api/reservas", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["id_reserva"] == 1
    assert data["nombre"] == "Gonzalo"
