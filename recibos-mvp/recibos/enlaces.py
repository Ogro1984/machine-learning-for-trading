"""Enlaces firmados que se mandan por WhatsApp (exportar, activar plan), sin login."""

from __future__ import annotations

import base64
import hashlib
import hmac
import time
from typing import Optional

CADUCIDAD_SEGUNDOS = 7 * 24 * 3600


def firmar(datos: str, clave: str, ahora: Optional[int] = None) -> str:
    caduca = (ahora or int(time.time())) + CADUCIDAD_SEGUNDOS
    carga = f"{datos}|{caduca}"
    firma = hmac.new(clave.encode(), carga.encode(), hashlib.sha256).hexdigest()[:32]
    return base64.urlsafe_b64encode(f"{carga}|{firma}".encode()).decode().rstrip("=")


def verificar(token: str, clave: str, ahora: Optional[int] = None) -> Optional[str]:
    """Devuelve los datos firmados, o None si el token es falso o ha caducado."""
    try:
        relleno = "=" * (-len(token) % 4)
        datos, caduca, firma = base64.urlsafe_b64decode(token + relleno).decode().rsplit("|", 2)
    except (ValueError, UnicodeDecodeError):
        return None
    esperada = hmac.new(clave.encode(), f"{datos}|{caduca}".encode(), hashlib.sha256).hexdigest()[:32]
    if not hmac.compare_digest(esperada, firma):
        return None
    if int(caduca) < (ahora or int(time.time())):
        return None
    return datos
