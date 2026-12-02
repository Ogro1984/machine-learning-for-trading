"""Flujo principal: de un archivo recibido a un gasto guardado y una respuesta."""

from __future__ import annotations

import hashlib
import mimetypes
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from recibos.db import Gasto, Usuario
from recibos.extractor import Extractor
from recibos.reglas import evaluar, normalizar_nif

LIMITE_RECIBOS_MES = {"gratis": 10, "basico": 60, "pro": 200}
TIPOS_ADMITIDOS = {"image/jpeg", "image/png", "image/webp", "image/gif", "application/pdf"}
PATRON_NIF = re.compile(r"^\s*(ES)?([0-9XYZ][0-9]{7}[A-Z]|[A-HJ-NP-SUVW][0-9]{7}[0-9A-J])\s*$", re.I)


@dataclass
class Respuesta:
    texto: str
    gasto: Optional[Gasto] = None


def euros(valor: Optional[float]) -> str:
    if valor is None:
        return "?"
    return f"{valor:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def recibos_del_mes(sesion: Session, usuario: Usuario, momento: Optional[datetime] = None) -> int:
    momento = momento or datetime.now(timezone.utc)
    inicio = momento.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    consulta = select(func.count(Gasto.id)).where(
        Gasto.usuario_id == usuario.id, Gasto.creado >= inicio, Gasto.estado != "descartado"
    )
    return sesion.scalar(consulta) or 0


def guardar_archivo(carpeta: Path, usuario: Usuario, huella: str, tipo_mime: str, contenido: bytes) -> str:
    extension = mimetypes.guess_extension(tipo_mime) or ".bin"
    destino = carpeta / str(usuario.id) / f"{huella[:20]}{extension}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    return str(destino)


def texto_confirmacion(gasto: Gasto) -> str:
    fecha = "?"
    if gasto.fecha:
        a, m, d = gasto.fecha.split("-")
        fecha = f"{d}/{m}/{a}"
    lineas = [f"Guardado: {gasto.proveedor or 'proveedor ?'} · {euros(gasto.total)} · {fecha}"]
    if gasto.iva_deducible:
        lineas.append(f"IVA deducible: {euros(gasto.cuota_deducible)}")
    elif gasto.cuota_total:
        motivo = next((m for m in gasto.motivos or [] if "NIF" in m), "sin factura a tu nombre")
        lineas.append(f"IVA no deducible ({motivo.split(':')[0].strip()})")
    if gasto.estado == "dudoso" and gasto.preguntas:
        lineas.append("")
        lineas.append(gasto.preguntas[0])
    if gasto.extra:
        lineas.append("(Recibo extra: has superado el límite de tu plan este mes, se cobra a 0,10 €)")
    return "\n".join(lineas)


def procesar_documento(
    sesion: Session,
    usuario: Usuario,
    contenido: bytes,
    tipo_mime: str,
    origen: str,
    extractor: Extractor,
    carpeta_archivos: Path,
) -> Respuesta:
    if tipo_mime not in TIPOS_ADMITIDOS:
        return Respuesta("Ese formato no lo puedo leer. Envía una foto (JPG o PNG) o un PDF.")

    huella = hashlib.sha256(contenido).hexdigest()
    repetido = sesion.scalar(select(Gasto).where(Gasto.usuario_id == usuario.id, Gasto.huella == huella))
    if repetido:
        return Respuesta("Este ticket ya lo tenía guardado, no lo cuento dos veces.", repetido)

    usados = recibos_del_mes(sesion, usuario)
    limite = LIMITE_RECIBOS_MES.get(usuario.plan, 10)
    extra = usados >= limite
    if extra and usuario.plan == "gratis":
        return Respuesta(
            f"Has usado los {limite} recibos gratis de este mes. "
            "Con el plan Básico (7 €/mes) tienes 60 al mes y la exportación para tu gestoría. "
            "Escribe PLANES para ver cómo activarlo."
        )

    ruta = guardar_archivo(carpeta_archivos, usuario, huella, tipo_mime, contenido)
    resultado = extractor.extraer(contenido, tipo_mime)
    gasto = Gasto(
        usuario_id=usuario.id,
        origen=origen,
        archivo=ruta,
        huella=huella,
        extra=extra,
        modelo=resultado.modelo,
        coste_usd=resultado.coste_usd,
    )

    if resultado.ticket is None:
        gasto.estado = "error"
        gasto.motivos = [resultado.error or "Error desconocido"]
        sesion.add(gasto)
        sesion.commit()
        return Respuesta(
            "No he podido leer este ticket ahora mismo. Lo reviso y te aviso; "
            "si es urgente, envía otra foto más nítida.",
            gasto,
        )

    ticket = resultado.ticket
    evaluacion = evaluar(ticket, usuario.nif)
    base = sum(l.base_imponible for l in ticket.lineas_iva) if ticket.lineas_iva else None
    cuota = sum(l.cuota_iva for l in ticket.lineas_iva) if ticket.lineas_iva else None
    gasto.estado = evaluacion.estado
    gasto.fecha = ticket.fecha
    gasto.trimestre = evaluacion.trimestre
    gasto.proveedor = ticket.proveedor
    gasto.nif_emisor = normalizar_nif(ticket.nif_emisor)
    gasto.nif_receptor = normalizar_nif(ticket.nif_receptor)
    gasto.tipo_documento = ticket.tipo_documento
    gasto.categoria = ticket.categoria
    gasto.concepto = ticket.concepto
    gasto.base_total = round(base, 2) if base is not None else None
    gasto.cuota_total = round(cuota, 2) if cuota is not None else None
    gasto.total = ticket.total
    gasto.iva_deducible = evaluacion.iva_deducible
    gasto.cuota_deducible = evaluacion.cuota_deducible
    gasto.motivos = evaluacion.motivos
    gasto.preguntas = evaluacion.preguntas
    gasto.datos_ia = ticket.model_dump()
    sesion.add(gasto)
    sesion.commit()

    if evaluacion.estado == "descartado":
        return Respuesta(evaluacion.preguntas[0], gasto)
    return Respuesta(texto_confirmacion(gasto), gasto)


AYUDA = (
    "Envíame una foto o un PDF de cada ticket o factura y lo guardo.\n"
    "Comandos: NIF (para guardar tu NIF), EXPORTAR (paquete del trimestre para tu gestoría), PLANES."
)


def procesar_texto(
    sesion: Session,
    usuario: Usuario,
    texto: str,
    enlace_exportar: Callable[[Usuario], str],
    enlace_planes: Callable[[Usuario], str],
) -> str:
    limpio = texto.strip()
    orden = limpio.upper()

    coincide = PATRON_NIF.match(limpio.replace(" ", "").replace("-", ""))
    if coincide or orden.startswith("NIF "):
        candidato = normalizar_nif(limpio[4:] if orden.startswith("NIF ") else limpio)
        if candidato and PATRON_NIF.match(candidato):
            usuario.nif = candidato
            sesion.commit()
            return f"Guardado tu NIF {candidato}. Lo uso para saber qué IVA puedes deducir."
        return "Ese NIF no parece válido. Escríbelo así: NIF 12345678Z"

    if orden in {"EXPORTAR", "EXPORTAR TRIMESTRE"}:
        if usuario.plan == "gratis":
            return "La exportación para la gestoría está en los planes de pago. Escribe PLANES."
        return f"Aquí tienes el paquete del trimestre (Excel + ZIP con los tickets):\n{enlace_exportar(usuario)}"

    if orden in {"PLANES", "PLAN"}:
        return (
            "Básico: 7 €/mes, 60 recibos y exportación trimestral.\n"
            "Pro: 12 €/mes, 200 recibos.\n"
            f"Actívalo aquí: {enlace_planes(usuario)}"
        )

    if orden in {"AYUDA", "HOLA", "INFO", "?"}:
        return AYUDA

    # Si hay un gasto esperando respuesta, el texto es la respuesta a esa duda.
    pendiente = sesion.scalar(
        select(Gasto)
        .where(Gasto.usuario_id == usuario.id, Gasto.estado == "dudoso")
        .order_by(Gasto.creado.desc())
        .limit(1)
    )
    if pendiente:
        pendiente.nota_usuario = limpio[:1000]
        pendiente.estado = "respondido"
        sesion.commit()
        return "Gracias, lo anoto en ese ticket para tu gestoría."

    return AYUDA
