from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Optional

import pytest
from PIL import Image

from recibos.extractor import ResultadoExtraccion
from recibos.schema import LineaIVA, TicketExtraido

NIF_USUARIO = "12345678Z"


def hacer_ticket(**cambios) -> TicketExtraido:
    datos = dict(
        es_documento_de_gasto=True,
        tipo_documento="factura_simplificada_con_nif",
        fecha="2026-11-12",
        proveedor="Papelería López S.L.",
        nif_emisor="B12345678",
        nif_receptor=NIF_USUARIO,
        numero_documento="F-001",
        lineas_iva=[LineaIVA(tipo_iva=21, base_imponible=10.0, cuota_iva=2.1)],
        total=12.1,
        moneda="EUR",
        categoria="material_oficina",
        concepto="Folios y bolígrafos",
        dudas=[],
    )
    datos.update(cambios)
    return TicketExtraido(**datos)


def imagen_png(color: str = "white", tam: tuple[int, int] = (40, 60)) -> bytes:
    salida = io.BytesIO()
    Image.new("RGB", tam, color).save(salida, format="PNG")
    return salida.getvalue()


@dataclass
class ExtractorFalso:
    ticket: Optional[TicketExtraido] = None
    error: Optional[str] = None
    llamadas: int = 0

    def extraer(self, contenido: bytes, tipo_mime: str) -> ResultadoExtraccion:
        self.llamadas += 1
        return ResultadoExtraccion(
            ticket=None if self.error else (self.ticket or hacer_ticket()),
            modelo="falso",
            coste_usd=0.02,
            error=self.error,
        )


@dataclass
class WhatsAppFalso:
    enviados: list[tuple[str, str]] = field(default_factory=list)
    archivos: dict[str, tuple[bytes, str]] = field(default_factory=dict)

    def descargar(self, media_id: str) -> tuple[bytes, str]:
        return self.archivos[media_id]

    def enviar_texto(self, telefono: str, texto: str) -> None:
        self.enviados.append((telefono, texto))


@pytest.fixture
def sesion(tmp_path):
    from recibos.db import crear_sesiones

    Sesiones = crear_sesiones(f"sqlite:///{tmp_path / 'test.db'}")
    with Sesiones() as s:
        yield s
