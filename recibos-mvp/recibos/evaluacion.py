"""Semana 1: medir cuánto acierta la extracción, campo a campo.

Uso:
    python -m recibos.evaluacion borrador --tickets datos/tickets --salida datos/etiquetas.csv
        Lee los tickets con la IA y escribe un CSV de etiquetas en borrador
        para que lo corrijas a mano (más rápido que etiquetar de cero).

    python -m recibos.evaluacion medir --tickets datos/tickets --etiquetas datos/etiquetas.csv
        Compara la extracción con tus etiquetas y escribe un informe.

Las respuestas de la API se guardan en caché por modelo, esfuerzo y versión
de las instrucciones: volver a medir sin cambiar nada no cuesta dinero, y
un cambio de prompt o de modelo se compara contra la misma línea base.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import mimetypes
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from recibos.extractor import INSTRUCCIONES, MODELO_POR_DEFECTO, Extractor, ResultadoExtraccion
from recibos.reglas import normalizar_nif
from recibos.schema import TicketExtraido

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf"}

COLUMNAS = [
    "archivo",
    "es_documento_de_gasto",
    "tipo_documento",
    "fecha",
    "proveedor",
    "nif_emisor",
    "nif_receptor",
    "base_total",
    "cuota_total",
    "total",
    "categoria",
]

# Campos sin los que el gasto no vale: la meta del plan es > 95 % en estos.
CAMPOS_CRITICOS = ["fecha", "nif_emisor", "total"]


# ---------------------------------------------------------------- normalización


def _vacio(valor: Optional[str]) -> bool:
    return valor is None or str(valor).strip() == ""


def _texto(valor: Optional[str]) -> str:
    sin_tildes = unicodedata.normalize("NFKD", str(valor or "")).encode("ascii", "ignore").decode()
    sin_tildes = re.sub(r"\b(s\.?l\.?u?|s\.?a\.?u?|s\.?coop)\b\.?", " ", sin_tildes.lower())
    return re.sub(r"[^a-z0-9]+", " ", sin_tildes).strip()


def _numero(valor) -> Optional[float]:
    if _vacio(valor):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().replace("€", "").replace(" ", "")
    if "," in texto and "." in texto:  # 1.234,56
        texto = texto.replace(".", "").replace(",", ".")
    else:
        texto = texto.replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def _booleano(valor) -> Optional[bool]:
    if _vacio(valor):
        return None
    return str(valor).strip().lower() in {"1", "true", "si", "sí", "s", "yes", "verdadero"}


def comparar(campo: str, esperado, obtenido) -> bool:
    """True si el valor obtenido coincide con la etiqueta para ese campo."""
    if campo in ("base_total", "cuota_total", "total"):
        e, o = _numero(esperado), _numero(obtenido)
        if e is None or o is None:
            return e is None and o is None
        return abs(e - o) <= 0.01
    if campo in ("nif_emisor", "nif_receptor"):
        return normalizar_nif(esperado) == normalizar_nif(obtenido)
    if campo == "es_documento_de_gasto":
        return _booleano(esperado) == _booleano(obtenido)
    if campo == "proveedor":
        e, o = _texto(esperado), _texto(obtenido)
        if not e or not o:
            return not e and not o
        return e == o or e in o or o in e or difflib.SequenceMatcher(None, e, o).ratio() >= 0.8
    # fecha, tipo_documento, categoria: coincidencia exacta
    e = "" if _vacio(esperado) else str(esperado).strip()
    o = "" if _vacio(obtenido) else str(obtenido).strip()
    return e == o


def fila_desde_ticket(archivo: str, ticket: Optional[TicketExtraido]) -> dict:
    if ticket is None:
        return {"archivo": archivo}
    base = sum(l.base_imponible for l in ticket.lineas_iva) if ticket.lineas_iva else None
    cuota = sum(l.cuota_iva for l in ticket.lineas_iva) if ticket.lineas_iva else None
    return {
        "archivo": archivo,
        "es_documento_de_gasto": "si" if ticket.es_documento_de_gasto else "no",
        "tipo_documento": ticket.tipo_documento,
        "fecha": ticket.fecha or "",
        "proveedor": ticket.proveedor or "",
        "nif_emisor": normalizar_nif(ticket.nif_emisor) or "",
        "nif_receptor": normalizar_nif(ticket.nif_receptor) or "",
        "base_total": "" if base is None else f"{base:.2f}",
        "cuota_total": "" if cuota is None else f"{cuota:.2f}",
        "total": "" if ticket.total is None else f"{ticket.total:.2f}",
        "categoria": ticket.categoria,
    }


# ---------------------------------------------------------------------- caché


def huella_configuracion(modelo: str, esfuerzo: str) -> str:
    esquema = json.dumps(TicketExtraido.model_json_schema(), sort_keys=True)
    contenido = f"{modelo}|{esfuerzo}|{INSTRUCCIONES}|{esquema}"
    return hashlib.sha256(contenido.encode()).hexdigest()[:12]


@dataclass
class ExtraccionEnCache:
    extractor: Extractor
    carpeta: Path
    refrescar: bool = False

    def extraer(self, ruta: Path) -> tuple[ResultadoExtraccion, bool]:
        """Devuelve (resultado, venia_de_cache)."""
        contenido = ruta.read_bytes()
        clave = hashlib.sha256(contenido).hexdigest()[:20]
        destino = self.carpeta / f"{clave}.json"
        if destino.exists() and not self.refrescar:
            datos = json.loads(destino.read_text())
            ticket = TicketExtraido.model_validate(datos["ticket"]) if datos["ticket"] else None
            datos["ticket"] = ticket
            return ResultadoExtraccion(**datos), True

        tipo = mimetypes.guess_type(ruta.name)[0] or "image/jpeg"
        resultado = self.extractor.extraer(contenido, tipo)
        if resultado.error is None:  # no guardes fallos transitorios
            self.carpeta.mkdir(parents=True, exist_ok=True)
            datos = resultado.__dict__ | {
                "ticket": resultado.ticket.model_dump() if resultado.ticket else None
            }
            destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2))
        return resultado, False


# --------------------------------------------------------------------- medida


@dataclass
class Informe:
    n: int = 0
    aciertos: dict[str, int] = field(default_factory=dict)
    errores: list[dict] = field(default_factory=list)
    criticos_todos_bien: int = 0
    fallos_api: list[str] = field(default_factory=list)
    coste_usd: float = 0.0
    llamadas_api: int = 0

    def precision(self, campo: str) -> float:
        return self.aciertos.get(campo, 0) / self.n if self.n else 0.0


def listar_tickets(carpeta: Path) -> list[Path]:
    return sorted(p for p in carpeta.iterdir() if p.suffix.lower() in EXTENSIONES)


def leer_etiquetas(ruta: Path) -> dict[str, dict]:
    with ruta.open(newline="", encoding="utf-8") as f:
        return {fila["archivo"]: fila for fila in csv.DictReader(f)}


def medir(
    tickets: list[Path],
    etiquetas: dict[str, dict],
    extraer: Callable[[Path], tuple[ResultadoExtraccion, bool]],
) -> Informe:
    informe = Informe()
    campos = COLUMNAS[1:]
    for ruta in tickets:
        etiqueta = etiquetas.get(ruta.name)
        if etiqueta is None:
            continue
        resultado, de_cache = extraer(ruta)
        if not de_cache:
            informe.llamadas_api += 1
            informe.coste_usd += resultado.coste_usd
        informe.n += 1
        if resultado.error:
            informe.fallos_api.append(f"{ruta.name}: {resultado.error}")
        obtenido = fila_desde_ticket(ruta.name, resultado.ticket)
        criticos_ok = True
        for campo in campos:
            ok = comparar(campo, etiqueta.get(campo), obtenido.get(campo))
            if ok:
                informe.aciertos[campo] = informe.aciertos.get(campo, 0) + 1
            else:
                informe.errores.append(
                    {
                        "archivo": ruta.name,
                        "campo": campo,
                        "esperado": etiqueta.get(campo, ""),
                        "obtenido": obtenido.get(campo, ""),
                    }
                )
                if campo in CAMPOS_CRITICOS:
                    criticos_ok = False
        if criticos_ok:
            informe.criticos_todos_bien += 1
    return informe


def informe_markdown(informe: Informe, modelo: str, esfuerzo: str, huella: str) -> str:
    lineas = [
        "# Informe de extracción",
        "",
        f"Modelo `{modelo}`, esfuerzo `{esfuerzo}`, configuración `{huella}`. Tickets medidos: {informe.n}.",
        "",
    ]
    if informe.n:
        lineas += [
            f"Tickets con fecha, NIF del emisor y total correctos a la vez: "
            f"**{informe.criticos_todos_bien / informe.n:.1%}** (meta: más del 95 %).",
            "",
            "| Campo | Acierto | Aciertos |",
            "| --- | --- | --- |",
        ]
        for campo in COLUMNAS[1:]:
            marca = " (crítico)" if campo in CAMPOS_CRITICOS else ""
            lineas.append(
                f"| {campo}{marca} | {informe.precision(campo):.1%} | {informe.aciertos.get(campo, 0)}/{informe.n} |"
            )
        lineas.append("")
    llamadas = max(informe.llamadas_api, 1)
    lineas += [
        f"Llamadas nuevas a la API: {informe.llamadas_api}. "
        f"Coste de esas llamadas: ${informe.coste_usd:.4f} "
        f"(${informe.coste_usd / llamadas:.4f} por ticket).",
        "",
    ]
    if informe.fallos_api:
        lineas += ["## Fallos de la API", ""] + [f"- {f}" for f in informe.fallos_api] + [""]
    if informe.errores:
        lineas += ["## Errores", "", "| Archivo | Campo | Esperado | Obtenido |", "| --- | --- | --- | --- |"]
        for e in informe.errores:
            lineas.append(f"| {e['archivo']} | {e['campo']} | {e['esperado']} | {e['obtenido']} |")
    return "\n".join(lineas) + "\n"


# ------------------------------------------------------------------------ CLI


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="orden", required=True)
    for nombre in ("borrador", "medir"):
        p = sub.add_parser(nombre)
        p.add_argument("--tickets", type=Path, required=True)
        p.add_argument("--modelo", default=MODELO_POR_DEFECTO)
        p.add_argument("--esfuerzo", default="low", choices=["low", "medium", "high", "xhigh", "max"])
        p.add_argument("--cache", type=Path, default=Path("cache/extracciones"))
        p.add_argument("--refrescar", action="store_true", help="ignora la caché y vuelve a llamar a la API")
    sub.choices["borrador"].add_argument("--salida", type=Path, required=True)
    sub.choices["medir"].add_argument("--etiquetas", type=Path, required=True)
    sub.choices["medir"].add_argument("--informe", type=Path, default=Path("informes/extraccion.md"))
    args = parser.parse_args(argv)

    from recibos.extractor import ExtractorClaude  # importa el SDK solo al usar la CLI

    huella = huella_configuracion(args.modelo, args.esfuerzo)
    cache = ExtraccionEnCache(
        ExtractorClaude(modelo=args.modelo, esfuerzo=args.esfuerzo),
        args.cache / args.modelo / huella,
        refrescar=args.refrescar,
    )
    tickets = listar_tickets(args.tickets)
    if not tickets:
        print(f"No hay tickets en {args.tickets}", file=sys.stderr)
        return 1

    if args.orden == "borrador":
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=COLUMNAS)
            escritor.writeheader()
            for ruta in tickets:
                resultado, _ = cache.extraer(ruta)
                if resultado.error:
                    print(f"{ruta.name}: {resultado.error}", file=sys.stderr)
                escritor.writerow(fila_desde_ticket(ruta.name, resultado.ticket))
        print(f"Borrador escrito en {args.salida}. Corrígelo a mano antes de medir.")
        return 0

    informe = medir(tickets, leer_etiquetas(args.etiquetas), cache.extraer)
    texto = informe_markdown(informe, args.modelo, args.esfuerzo, huella)
    args.informe.parent.mkdir(parents=True, exist_ok=True)
    args.informe.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
