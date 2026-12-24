"""Pruebas del flujo de reservas con aprobación del personal."""

from __future__ import annotations

RESERVA = {
    "nombre": "Gonzalo",
    "telefono": "3001234567",
    "fecha": "2026-12-24",
    "hora": "20:00",
    "personas": 4,
    "id_mesa": 1,
}


def _crear_reserva(client, **cambios):
    payload = {**RESERVA, **cambios}
    return client.post("/api/reservas", json=payload)


def test_cliente_crea_reserva_pendiente_y_la_consulta(client):
    resp = _crear_reserva(client)
    assert resp.status_code == 201
    data = resp.json()
    assert data["estado"] == "pendiente"
    assert data["codigo"] == "RV-0001"
    assert data["id_mesa"] == 1

    consulta = client.get(f"/api/reservas/{data['codigo']}")
    assert consulta.status_code == 200
    assert consulta.json()["estado"] == "pendiente"


def test_cliente_no_puede_aprobar_reservas(client):
    rid = _crear_reserva(client).json()["id_reserva"]
    resp = client.patch(f"/api/reservas/{rid}/estado", json={"estado": "aceptada"})
    assert resp.status_code == 401


def test_mesero_aprueba_y_rechaza_reservas(client, mesero_headers, admin_headers):
    r1 = _crear_reserva(client).json()
    r2 = _crear_reserva(client, fecha="2026-12-25").json()

    assert client.get("/api/reservas", headers=mesero_headers).status_code == 200
    resp = client.patch(
        f"/api/reservas/{r1['id_reserva']}/estado",
        json={"estado": "aceptada"},
        headers=mesero_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == "aceptada"

    resp = client.patch(
        f"/api/reservas/{r2['id_reserva']}/estado",
        json={"estado": "rechazada", "motivo": "Sin cupo"},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == "rechazada"
    assert resp.json()["motivo_rechazo"] == "Sin cupo"

    # No se puede resolver dos veces.
    resp = client.patch(
        f"/api/reservas/{r1['id_reserva']}/estado",
        json={"estado": "rechazada"},
        headers=mesero_headers,
    )
    assert resp.status_code == 400


def test_conflicto_de_mesa_fecha_hora_al_aprobar(client, mesero_headers):
    r1 = _crear_reserva(client).json()
    r2 = _crear_reserva(client, nombre="Otra persona").json()
    assert client.patch(
        f"/api/reservas/{r1['id_reserva']}/estado",
        json={"estado": "aceptada"},
        headers=mesero_headers,
    ).status_code == 200
    resp = client.patch(
        f"/api/reservas/{r2['id_reserva']}/estado",
        json={"estado": "aceptada"},
        headers=mesero_headers,
    )
    assert resp.status_code == 400
    assert "ya está reservada" in resp.json()["detail"]


def test_reserva_con_mesa_inexistente(client):
    assert _crear_reserva(client, id_mesa=999).status_code == 404
