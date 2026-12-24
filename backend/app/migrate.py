"""Migraciones ligeras e idempotentes para bases SQLite ya existentes.

``Base.metadata.create_all`` crea tablas nuevas pero no añade columnas a tablas
que ya existían en versiones anteriores del proyecto. Este módulo aplica los
``ALTER TABLE`` necesarios de forma segura y repetible.
"""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

# Columnas añadidas a `reservas` respecto al esquema original.
RESERVAS_COLUMNAS_NUEVAS = {
    "codigo": "VARCHAR(20)",
    "id_mesa": "INTEGER REFERENCES mesas(id_mesa)",
    "estado": "VARCHAR(20) NOT NULL DEFAULT 'pendiente'",
    "motivo_rechazo": "VARCHAR(300)",
    "creado_en": "DATETIME",
    "resuelto_en": "DATETIME",
}


def migrar_bd(engine: Engine) -> None:
    """Asegura que las columnas nuevas existan en bases de datos antiguas."""
    if not inspect(engine).has_table("reservas"):
        return

    existentes = {col["name"] for col in inspect(engine).get_columns("reservas")}
    cambios = False
    with engine.begin() as conn:
        for nombre, definicion in RESERVAS_COLUMNAS_NUEVAS.items():
            if nombre not in existentes:
                conn.execute(text(f"ALTER TABLE reservas ADD COLUMN {nombre} {definicion}"))
                cambios = True

        # Codifica las reservas históricas que no tenían código.
        conn.execute(
            text(
                "UPDATE reservas SET codigo = printf('RV-%04d', id_reserva) "
                "WHERE codigo IS NULL OR codigo = ''"
            )
        )
        conn.execute(
            text(
                "UPDATE reservas SET creado_en = CURRENT_TIMESTAMP "
                "WHERE creado_en IS NULL"
            )
        )

    if cambios:
        # Refresca el caché de reflexión tras ALTER TABLE.
        inspect(engine).get_columns("reservas")
