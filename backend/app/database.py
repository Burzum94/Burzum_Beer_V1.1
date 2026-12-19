"""Configuración de la base de datos y sesión de SQLAlchemy.

Usa SQLite por defecto, pero la URL puede sobreescribirse (por ejemplo para
pruebas o PostgreSQL) mediante la variable de entorno ``DATABASE_URL``.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Ruta por defecto: archivo SQLite junto a la carpeta backend (ruta absoluta),
# para que funcione sin importar desde qué directorio se ejecute uvicorn.
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "burzum_beer.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

# ``check_same_thread`` solo aplica a SQLite.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    class_=Session,
    future=True,
)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:
    """Activa el soporte de claves foráneas en SQLite."""
    if DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class Base(DeclarativeBase):
    """Clase base declarativa para los modelos ORM."""


def get_db() -> Generator[Session, None, None]:
    """Dependencia de FastAPI: provee una sesión por petición."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
