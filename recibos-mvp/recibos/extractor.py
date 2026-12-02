"""Lectura de tickets con la API de Claude (visión + salida estructurada)."""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass, field
from typing import Optional, Protocol

import anthropic
from PIL import Image

from recibos.schema import TicketExtraido

MODELO_POR_DEFECTO = "claude-opus-5-5"

# Precio por millón de tokens (entrada, salida, lectura de caché) en USD.
# Fuente: tabla de modelos de la documentación de Anthropic, noviembre de 2026.
PRECIOS_USD_POR_MTOK = {
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}

# Lado largo máximo de la imagen enviada: más píxeles no mejoran la lectura
# de un ticket y sí suben los tokens.
LADO_MAXIMO_PX = 1568

INSTRUCCIONES = """Eres un asistente que lee tickets, recibos y facturas de gastos de autónomos en España.

Extrae los datos tal y como aparecen impresos en el documento. Reglas:
- No inventes nada. Si un dato no aparece o no se lee, devuelve null y explícalo en `dudas`.
- Fecha en formato AAAA-MM-DD. En España la fecha impresa suele ser DD/MM/AAAA.
- Importes en euros con punto decimal (12,50 € -> 12.5).
- NIF sin espacios, puntos ni guiones, en mayúsculas.
- `nif_receptor` solo si el NIF del comprador está impreso en el documento.
- `tipo_documento`:
  - "ticket": ticket de caja sin datos del comprador.
  - "factura_simplificada_con_nif": simplificada que sí lleva NIF y domicilio del comprador.
  - "factura_completa": factura con datos completos de emisor y receptor.
  - "factura_pendiente": proforma, presupuesto, pedido o factura que indica que está pendiente de pago.
  - "otro": albaranes, justificantes de transferencia y similares.
- `lineas_iva`: una línea por cada tipo de IVA del desglose. Si solo aparece el total con "IVA incluido" sin desglose, deja la lista vacía.
- `categoria`: la que mejor describa el gasto para la contabilidad de un autónomo.
- Si la imagen no es un documento de gasto, marca `es_documento_de_gasto` como false.
- Anota en `dudas` cualquier campo ilegible, cortado, tachado o ambiguo."""


@dataclass
class ResultadoExtraccion:
    ticket: Optional[TicketExtraido]
    modelo: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    tokens_cache_leidos: int = 0
    coste_usd: float = 0.0
    rechazado: bool = False
    error: Optional[str] = None
    notas: list[str] = field(default_factory=list)


class Extractor(Protocol):
    def extraer(self, contenido: bytes, tipo_mime: str) -> ResultadoExtraccion: ...


def preparar_imagen(contenido: bytes) -> tuple[bytes, str]:
    """Reduce la imagen a LADO_MAXIMO_PX y la convierte a JPEG."""
    imagen = Image.open(io.BytesIO(contenido))
    imagen = imagen.convert("RGB")
    imagen.thumbnail((LADO_MAXIMO_PX, LADO_MAXIMO_PX))
    salida = io.BytesIO()
    imagen.save(salida, format="JPEG", quality=88)
    return salida.getvalue(), "image/jpeg"


def bloque_documento(contenido: bytes, tipo_mime: str) -> dict:
    """Bloque de contenido para la API: imagen o PDF."""
    if tipo_mime == "application/pdf":
        datos = base64.standard_b64encode(contenido).decode("ascii")
        return {
            "type": "document",
            "source": {"type": "base64", "media_type": "application/pdf", "data": datos},
        }
    jpeg, mime = preparar_imagen(contenido)
    datos = base64.standard_b64encode(jpeg).decode("ascii")
    return {"type": "image", "source": {"type": "base64", "media_type": mime, "data": datos}}


def coste_usd(modelo: str, entrada: int, salida: int, cache_leidos: int) -> float:
    precio_in, precio_out, precio_cache = PRECIOS_USD_POR_MTOK.get(modelo, (0.0, 0.0, 0.0))
    return (entrada * precio_in + salida * precio_out + cache_leidos * precio_cache) / 1_000_000


class ExtractorClaude:
    """Extractor real. Usa la API de Claude con salida estructurada.

    Las credenciales se resuelven del entorno (ANTHROPIC_API_KEY o un perfil
    de `ant auth login`).
    """

    def __init__(
        self,
        modelo: str = MODELO_POR_DEFECTO,
        esfuerzo: str = "low",
        cliente: Optional[anthropic.Anthropic] = None,
    ) -> None:
        self.modelo = modelo
        self.esfuerzo = esfuerzo
        self.cliente = cliente or anthropic.Anthropic()

    def extraer(self, contenido: bytes, tipo_mime: str) -> ResultadoExtraccion:
        resultado = ResultadoExtraccion(ticket=None, modelo=self.modelo)
        try:
            bloque = bloque_documento(contenido, tipo_mime)
        except Exception as exc:  # imagen corrupta o formato no soportado (p. ej. HEIC)
            resultado.error = f"No se pudo leer el archivo: {exc}"
            return resultado

        peticion = dict(
            model=self.modelo,
            max_tokens=4096,
            system=[{"type": "text", "text": INSTRUCCIONES, "cache_control": {"type": "ephemeral"}}],
            messages=[
                {
                    "role": "user",
                    "content": [bloque, {"type": "text", "text": "Extrae los datos de este documento."}],
                }
            ],
            output_format=TicketExtraido,
            output_config={"effort": self.esfuerzo},
        )
        try:
            if self.modelo in ("claude-opus-5-5", "claude-sonnet-5-5"):
                # Si un clasificador de seguridad rechaza la petición, la API la
                # repite con un modelo alternativo dentro de la misma llamada.
                respuesta = self.cliente.beta.messages.parse(
                    **peticion,
                    betas=["server-side-fallback-2026-07-01"],
                    fallbacks="default",
                )
            else:
                respuesta = self.cliente.beta.messages.parse(**peticion)
        except anthropic.RateLimitError as exc:
            resultado.error = f"Límite de peticiones: {exc.message}"
            return resultado
        except anthropic.APIStatusError as exc:
            resultado.error = f"Error de la API ({exc.status_code}): {exc.message}"
            return resultado
        except anthropic.APIConnectionError:
            resultado.error = "Sin conexión con la API"
            return resultado

        uso = respuesta.usage
        resultado.tokens_entrada = (uso.input_tokens or 0) + (uso.cache_creation_input_tokens or 0)
        resultado.tokens_salida = uso.output_tokens or 0
        resultado.tokens_cache_leidos = uso.cache_read_input_tokens or 0
        resultado.coste_usd = coste_usd(
            respuesta.model or self.modelo,
            resultado.tokens_entrada,
            resultado.tokens_salida,
            resultado.tokens_cache_leidos,
        )

        if respuesta.stop_reason == "refusal":
            resultado.rechazado = True
            resultado.error = "La petición fue rechazada"
            return resultado
        if respuesta.stop_reason == "max_tokens":
            resultado.error = "Respuesta cortada por max_tokens"
            return resultado

        resultado.ticket = respuesta.parsed_output
        if resultado.ticket is None:
            resultado.error = "La respuesta no trae datos estructurados"
        return resultado
