"""Reglas fiscales fijas, en código y no en la IA.

La IA lee el documento; estas reglas deciden si el IVA es deducible y si
hay que preguntar al autónomo. Así una decisión fiscal nunca depende de
cómo responda el modelo ese día.

No es asesoramiento fiscal: la gestoría revisa siempre la exportación.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Literal, Optional

from recibos.schema import TicketExtraido

TIPOS_IVA_VALIDOS = {0.0, 4.0, 5.0, 10.0, 21.0}
TOLERANCIA_EUR = 0.02
# Plazo de prescripción fiscal: un gasto más antiguo es casi seguro un error de lectura.
ANTIGUEDAD_MAXIMA_DIAS = 4 * 366

Estado = Literal["ok", "dudoso", "descartado"]


@dataclass
class Evaluacion:
    estado: Estado
    iva_deducible: bool
    cuota_deducible: float
    trimestre: Optional[str]
    motivos: list[str] = field(default_factory=list)  # para el panel y la gestoría
    preguntas: list[str] = field(default_factory=list)  # para el autónomo, por WhatsApp


def normalizar_nif(nif: Optional[str]) -> Optional[str]:
    if not nif:
        return None
    limpio = re.sub(r"[^0-9A-Za-z]", "", nif).upper()
    if limpio.startswith("ES") and len(limpio) == 11:  # NIF-IVA intracomunitario
        limpio = limpio[2:]
    return limpio or None


def parsear_fecha(texto: Optional[str]) -> Optional[date]:
    if not texto:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def trimestre_de(fecha: Optional[date]) -> Optional[str]:
    if fecha is None:
        return None
    return f"{fecha.year}-T{(fecha.month - 1) // 3 + 1}"


def evaluar(ticket: TicketExtraido, nif_usuario: Optional[str], hoy: Optional[date] = None) -> Evaluacion:
    hoy = hoy or date.today()
    motivos: list[str] = []
    preguntas: list[str] = []

    if not ticket.es_documento_de_gasto:
        return Evaluacion(
            estado="descartado",
            iva_deducible=False,
            cuota_deducible=0.0,
            trimestre=None,
            motivos=["La imagen no parece un ticket ni una factura"],
            preguntas=["No he encontrado un ticket en la imagen. ¿Puedes enviarla otra vez, con el ticket entero y bien iluminado?"],
        )

    # Fecha
    fecha = parsear_fecha(ticket.fecha)
    if fecha is None:
        motivos.append("Fecha ilegible")
        preguntas.append("¿Qué fecha tiene el ticket? (DD/MM/AAAA)")
    elif fecha > hoy:
        motivos.append(f"Fecha en el futuro ({ticket.fecha})")
        preguntas.append(f"He leído la fecha {fecha:%d/%m/%Y}, que es futura. ¿Cuál es la correcta?")
    elif (hoy - fecha).days > ANTIGUEDAD_MAXIMA_DIAS:
        motivos.append(f"Fecha de hace más de 4 años ({ticket.fecha})")
        preguntas.append(f"He leído la fecha {fecha:%d/%m/%Y}. ¿Es correcta?")

    # Importes
    if ticket.total is None:
        motivos.append("Total ilegible")
        preguntas.append("¿Cuál es el importe total del ticket?")
    if ticket.moneda.upper() != "EUR":
        motivos.append(f"Moneda {ticket.moneda}: la gestoría tendrá que convertirla")

    suma_bases = sum(l.base_imponible for l in ticket.lineas_iva)
    suma_cuotas = sum(l.cuota_iva for l in ticket.lineas_iva)
    for linea in ticket.lineas_iva:
        if linea.tipo_iva not in TIPOS_IVA_VALIDOS:
            motivos.append(f"Tipo de IVA no habitual: {linea.tipo_iva:g} %")
        esperado = linea.base_imponible * linea.tipo_iva / 100
        if abs(esperado - linea.cuota_iva) > max(TOLERANCIA_EUR, 0.01 * linea.base_imponible):
            motivos.append(f"La cuota al {linea.tipo_iva:g} % no cuadra con su base")
    if ticket.lineas_iva and ticket.total is not None:
        if abs(suma_bases + suma_cuotas - ticket.total) > TOLERANCIA_EUR:
            motivos.append(
                f"Base + IVA ({suma_bases + suma_cuotas:.2f} €) no cuadra con el total ({ticket.total:.2f} €)"
            )
            preguntas.append(f"He leído un total de {ticket.total:.2f} €. ¿Es correcto?")

    # Factura pendiente frente a gasto pagado
    if ticket.tipo_documento == "factura_pendiente":
        motivos.append("Parece una proforma o factura pendiente de pago")
        preguntas.append("Parece una factura pendiente de pago o un presupuesto. ¿Ya está pagada?")

    # Dudas que señaló la propia IA
    for duda in ticket.dudas:
        motivos.append(f"Lectura dudosa: {duda}")
    if ticket.dudas and not preguntas:
        preguntas.append(
            "No he leído bien: " + "; ".join(ticket.dudas) + ". ¿Puedes confirmarlo o enviar otra foto?"
        )

    # IVA deducible: solo con factura completa o simplificada con el NIF del autónomo
    iva_deducible = False
    nif_doc = normalizar_nif(ticket.nif_receptor)
    nif_propio = normalizar_nif(nif_usuario)
    if ticket.tipo_documento in ("factura_completa", "factura_simplificada_con_nif"):
        if nif_doc and nif_propio and nif_doc == nif_propio:
            iva_deducible = True
        elif nif_doc and nif_propio:
            motivos.append(f"La factura está a nombre de otro NIF ({nif_doc})")
        elif not nif_doc:
            motivos.append("La factura no muestra tu NIF: IVA no deducible")
    elif ticket.tipo_documento == "ticket" and suma_cuotas > 0:
        motivos.append("Ticket sin tu NIF: IVA no deducible. Pide factura con tu NIF")

    cuota_deducible = round(suma_cuotas, 2) if iva_deducible else 0.0
    estado: Estado = "dudoso" if preguntas or ticket.dudas else "ok"

    return Evaluacion(
        estado=estado,
        iva_deducible=iva_deducible,
        cuota_deducible=cuota_deducible,
        trimestre=trimestre_de(fecha),
        motivos=motivos,
        preguntas=preguntas,
    )
