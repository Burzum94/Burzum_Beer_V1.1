"""Pruebas de autenticación y gestión de cuentas."""

from __future__ import annotations


def test_login_admin_y_mesero(client):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "burzum2026"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["usuario"]["rol"] == "admin"
    assert body["usuario"]["username"] == "admin"

    resp = client.post("/api/auth/login", json={"username": "mesero", "password": "burzum2026"})
    assert resp.status_code == 200
    assert resp.json()["usuario"]["rol"] == "mesero"


def test_login_credenciales_invalidas(client):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "mal"})
    assert resp.status_code == 401
    resp = client.post("/api/auth/login", json={"username": "nadie", "password": "burzum2026"})
    assert resp.status_code == 401


def test_me_y_logout(client, admin_headers):
    resp = client.get("/api/auth/me", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"

    assert client.get("/api/auth/me").status_code == 401
    resp = client.post("/api/auth/logout", headers=admin_headers)
    assert resp.status_code == 200
    # El token ya no sirve.
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401


def test_crear_usuario_solo_admin(client, admin_headers, mesero_headers):
    payload = {"username": "mesero2", "password": "claveSegura123", "rol": "mesero"}
    assert client.post("/api/auth/usuarios", json=payload).status_code == 401
    assert client.post("/api/auth/usuarios", json=payload, headers=mesero_headers).status_code == 403

    resp = client.post("/api/auth/usuarios", json=payload, headers=admin_headers)
    assert resp.status_code == 201
    assert resp.json()["rol"] == "mesero"

    # Duplicado
    assert client.post("/api/auth/usuarios", json=payload, headers=admin_headers).status_code == 400

    # Nuevo usuario puede iniciar sesión
    login = client.post("/api/auth/login", json={"username": "mesero2", "password": "claveSegura123"})
    assert login.status_code == 200
    assert login.json()["usuario"]["rol"] == "mesero"
