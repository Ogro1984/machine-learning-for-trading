"""Email de entrada: el autónomo reenvía tickets a <alias>@<dominio>.

Formato del webhook de Postmark Inbound. Otro proveedor (SES, Mailgun)
solo necesita otra función `leer_correo`.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Adjunto:
    nombre: str
    tipo_mime: str
    contenido: bytes


@dataclass
class CorreoEntrante:
    remitente: str
    alias: Optional[str]
    adjuntos: list[Adjunto] = field(default_factory=list)


def alias_desde_direccion(direccion: str, dominio: str) -> Optional[str]:
    """`ab12cd34@tickets.ejemplo.com` o `tickets+ab12cd34@...` -> `ab12cd34`."""
    direccion = direccion.strip().lower()
    local, _, dom = direccion.partition("@")
    if dom != dominio.lower() or not local:
        return None
    if "+" in local:
        local = local.split("+", 1)[1]
    return local or None


def leer_correo(carga: dict, dominio: str) -> CorreoEntrante:
    destinatarios = [d.get("Email", "") for d in carga.get("ToFull", []) or []]
    destinatarios += [carga.get("OriginalRecipient", "")]
    alias = next((a for a in (alias_desde_direccion(d, dominio) for d in destinatarios if d) if a), None)
    adjuntos = []
    for a in carga.get("Attachments", []) or []:
        try:
            contenido = base64.b64decode(a.get("Content", ""), validate=True)
        except ValueError:
            continue
        adjuntos.append(Adjunto(a.get("Name", "adjunto"), a.get("ContentType", "application/octet-stream"), contenido))
    return CorreoEntrante(remitente=carga.get("From", ""), alias=alias, adjuntos=adjuntos)
