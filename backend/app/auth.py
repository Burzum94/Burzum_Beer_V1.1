"""Dependencias de autenticación y control de acceso por rol."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models_db
from .database import get_db
from .security import hash_token

bearer_scheme = HTTPBearer(auto_error=False)
DURACION_SESION = timedelta(hours=8)


def ahora_utc() -> datetime:
    """Fecha/hora actual naive en UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def obtener_usuario_actual(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[models_db.Usuario]:
    """Resuelve el usuario activo a partir del token Bearer, o None si es cliente."""
    if credentials is None:
        return None

    token_hash = hash_token(credentials.credentials)
    sesion = db.scalar(
        select(models_db.Sesion).where(
            models_db.Sesion.token_hash == token_hash,
            models_db.Sesion.expira_en > ahora_utc(),
        )
    )
    if sesion is None or sesion.usuario is None or not sesion.usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida o expirada.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return sesion.usuario


def requerir_roles(*roles: str) -> Callable:
    """Fábrica de dependencias que exige sesión y uno de los roles indicados."""

    def dependencia(
        usuario: Optional[models_db.Usuario] = Depends(obtener_usuario_actual),
    ) -> models_db.Usuario:
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Debe iniciar sesión para realizar esta acción.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para realizar esta acción.",
            )
        return usuario

    return dependencia


requerir_personal = requerir_roles("admin", "mesero")
requerir_admin = requerir_roles("admin")


def requerir_cliente(
    usuario: Optional[models_db.Usuario] = Depends(obtener_usuario_actual),
) -> None:
    """Solo permite acciones de cliente: rechaza a cualquier personal logueado."""
    if usuario is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta acción es exclusiva de clientes. Cierre sesión para continuar.",
        )
