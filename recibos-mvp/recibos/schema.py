"""Datos que la IA extrae de cada ticket.

Este modelo es el contrato con Claude: se envía como esquema de salida
estructurada, así que la respuesta siempre llega con estos campos y tipos.
Las decisiones fiscales NO se piden a la IA: se calculan después en
`recibos.reglas` con código determinista.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

TipoDocumento = Literal[
    "ticket",  # factura simplificada sin datos del comprador
    "factura_simplificada_con_nif",  # simplificada con NIF y domicilio del comprador
    "factura_completa",
    "factura_pendiente",  # proforma, presupuesto o factura sin pagar
    "otro",
]

Categoria = Literal[
    "suministros",  # luz, agua, internet, teléfono
    "material_oficina",
    "software_suscripciones",
    "transporte",  # taxi, tren, avión, peajes, parking
    "combustible",
    "dietas",  # comidas y alojamiento
    "formacion",
    "servicios_profesionales",  # gestoría, abogados, freelances
    "publicidad",
    "equipos",  # ordenadores, móviles, maquinaria
    "alquiler",
    "seguros",
    "otros",
]


class LineaIVA(BaseModel):
    tipo_iva: float = Field(description="Porcentaje de IVA: 21, 10, 4, 5 o 0")
    base_imponible: float = Field(description="Base imponible de este tipo, en euros")
    cuota_iva: float = Field(description="Cuota de IVA de este tipo, en euros")


class TicketExtraido(BaseModel):
    es_documento_de_gasto: bool = Field(
        description="false si la imagen no es un ticket, recibo o factura"
    )
    tipo_documento: TipoDocumento
    fecha: Optional[str] = Field(description="Fecha de emisión en formato AAAA-MM-DD")
    proveedor: Optional[str] = Field(description="Nombre comercial o razón social del emisor")
    nif_emisor: Optional[str] = Field(description="NIF/CIF del emisor, sin espacios ni guiones")
    nif_receptor: Optional[str] = Field(
        description="NIF del comprador si aparece impreso en el documento; null si no aparece"
    )
    numero_documento: Optional[str]
    lineas_iva: list[LineaIVA] = Field(
        description="Desglose por tipo de IVA; vacío si el documento no lo desglosa"
    )
    total: Optional[float] = Field(description="Importe total pagado, en euros")
    moneda: str = Field(description="Código ISO de la moneda, normalmente EUR")
    categoria: Categoria
    concepto: Optional[str] = Field(description="Resumen breve de lo comprado, máximo 8 palabras")
    dudas: list[str] = Field(
        description=(
            "Campos ilegibles, cortados o ambiguos, en una frase corta cada uno. "
            "Vacío si todo se lee con claridad."
        )
    )
