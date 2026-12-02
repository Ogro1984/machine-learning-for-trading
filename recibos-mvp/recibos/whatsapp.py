"""WhatsApp Business Cloud API: verificación, lectura de mensajes, descargas y respuestas."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional

import httpx

URL_GRAPH = "https://graph.facebook.com"


@dataclass
class MensajeEntrante:
    telefono: str
    tipo: str  # image | document | text | otro
    media_id: Optional[str] = None
    tipo_mime: Optional[str] = None
    texto: Optional[str] = None
    id_mensaje: Optional[str] = None


def firma_valida(cuerpo: bytes, cabecera: Optional[str], secreto_app: str) -> bool:
    """Comprueba la cabecera X-Hub-Signature-256 que firma Meta con el secreto de la app."""
    if not secreto_app or not cabecera or not cabecera.startswith("sha256="):
        return False
    esperada = hmac.new(secreto_app.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, cabecera.removeprefix("sha256="))


def leer_mensajes(carga: dict) -> list[MensajeEntrante]:
    mensajes: list[MensajeEntrante] = []
    for entrada in carga.get("entry", []):
        for cambio in entrada.get("changes", []):
            for m in cambio.get("value", {}).get("messages", []) or []:
                tipo = m.get("type")
                base = dict(telefono=m.get("from", ""), id_mensaje=m.get("id"))
                if tipo == "image":
                    imagen = m.get("image", {})
                    mensajes.append(
                        MensajeEntrante(tipo="image", media_id=imagen.get("id"),
                                        tipo_mime=imagen.get("mime_type", "image/jpeg"), **base)
                    )
                elif tipo == "document":
                    doc = m.get("document", {})
                    mensajes.append(
                        MensajeEntrante(tipo="document", media_id=doc.get("id"),
                                        tipo_mime=doc.get("mime_type"), **base)
                    )
                elif tipo == "text":
                    mensajes.append(MensajeEntrante(tipo="text", texto=m.get("text", {}).get("body", ""), **base))
                else:
                    mensajes.append(MensajeEntrante(tipo="otro", **base))
    return mensajes


class ClienteWhatsApp:
    def __init__(self, token: str, phone_id: str, version: str = "v23.0", http: Optional[httpx.Client] = None):
        self.token = token
        self.phone_id = phone_id
        self.version = version
        self.http = http or httpx.Client(timeout=30)

    @property
    def _cabeceras(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    def descargar(self, media_id: str) -> tuple[bytes, str]:
        meta = self.http.get(f"{URL_GRAPH}/{self.version}/{media_id}", headers=self._cabeceras)
        meta.raise_for_status()
        datos = meta.json()
        archivo = self.http.get(datos["url"], headers=self._cabeceras)
        archivo.raise_for_status()
        return archivo.content, datos.get("mime_type", "application/octet-stream")

    def enviar_texto(self, telefono: str, texto: str) -> None:
        # Gratis dentro de las 24 h desde el último mensaje del cliente.
        # Fuera de esa ventana Meta exige una plantilla aprobada (de pago).
        respuesta = self.http.post(
            f"{URL_GRAPH}/{self.version}/{self.phone_id}/messages",
            headers=self._cabeceras,
            json={
                "messaging_product": "whatsapp",
                "to": telefono,
                "type": "text",
                "text": {"body": texto[:4096]},
            },
        )
        respuesta.raise_for_status()
