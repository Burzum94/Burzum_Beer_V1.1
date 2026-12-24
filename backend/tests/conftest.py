"""Fixtures compartidas para las pruebas."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Asegura que el paquete `app` sea importable al ejecutar pytest desde /backend.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# El lifespan de FastAPI usa el engine global de `app.database`. Lo apuntamos a
# una BD temporal para que pytest NUNCA cree ni modifique `backend/burzum_beer.db`.
BOOTSTRAP_DB = Path(tempfile.gettempdir()) / "burzum_pytest_bootstrap.db"
if BOOTSTRAP_DB.exists():
    BOOTSTRAP_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{BOOTSTRAP_DB.as_posix()}"

from app import crud, security  # noqa: E402
from app.database import Base, engine as bootstrap_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402

# Acelera el hashing en pruebas sin debilitar producción (las iteraciones se
# guardan en cada hash, así que verify_password sigue siendo exacto).
security.ITERACIONES_PBKDF2 = 10_000


def pytest_sessionfinish(session, exitstatus):
    """Limpia la BD temporal usada por el lifespan."""
    bootstrap_engine.dispose()
    try:
        BOOTSTRAP_DB.unlink(missing_ok=True)
    except PermissionError:
        pass


@pytest.fixture()
def db_session():
    """Crea una BD SQLite en memoria nueva por prueba (idempotente)."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        crud.seed_database(db)
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """TestClient de FastAPI conectado a la BD en memoria de la prueba."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(client):
    """Cabeceras Bearer de una sesión de administrador."""
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "burzum2026"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['token']}"}


@pytest.fixture()
def mesero_headers(client):
    """Cabeceras Bearer de una sesión de mesero."""
    resp = client.post("/api/auth/login", json={"username": "mesero", "password": "burzum2026"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['token']}"}
