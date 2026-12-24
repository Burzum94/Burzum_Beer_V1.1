"""Utilidades de hashing de contraseñas y tokens de sesión."""

from __future__ import annotations

import hashlib
import hmac
import secrets

ITERACIONES_PBKDF2 = 310_000
ALGORITMO = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Devuelve un hash salteado PBKDF2-HMAC-SHA256 (nunca texto plano)."""
    salt = secrets.token_bytes(16)
    derivada = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERACIONES_PBKDF2
    )
    return f"{ALGORITMO}${ITERACIONES_PBKDF2}${salt.hex()}${derivada.hex()}"


def verify_password(password: str, almacenado: str) -> bool:
    """Verifica una contraseña en tiempo constante contra el hash almacenado."""
    try:
        algoritmo, iteraciones, salt_hex, hash_hex = almacenado.split("$")
        if algoritmo != ALGORITMO:
            return False
        derivada = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iteraciones),
        )
        return hmac.compare_digest(derivada.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


def generar_token() -> str:
    """Genera un token opaco de sesión criptográficamente aleatorio."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash SHA-256 del token para almacenarlo sin exponer el secreto en BD."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
