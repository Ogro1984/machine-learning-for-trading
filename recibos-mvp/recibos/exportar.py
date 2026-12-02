"""Paquete trimestral para la gestoría: Excel con los gastos y ZIP con los tickets."""

from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from recibos.db import Gasto

COLUMNAS = [
    ("Fecha", "fecha"),
    ("Proveedor", "proveedor"),
    ("NIF emisor", "nif_emisor"),
    ("Tipo de documento", "tipo_documento"),
    ("Categoría", "categoria"),
    ("Concepto", "concepto"),
    ("Base imponible (€)", "base_total"),
    ("Cuota IVA (€)", "cuota_total"),
    ("Total (€)", "total"),
    ("IVA deducible", "iva_deducible"),
    ("Cuota deducible (€)", "cuota_deducible"),
    ("Estado", "estado"),
    ("Avisos", "motivos"),
    ("Nota del autónomo", "nota_usuario"),
    ("Archivo en el ZIP", "_archivo_zip"),
]

AVISO = "Generado automáticamente. No es asesoramiento fiscal: revisa cada partida antes de declarar."


def _slug(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", texto).strip("-")[:40] or "sin-proveedor"


def nombre_en_zip(gasto: Gasto, indice: int) -> str:
    extension = Path(gasto.archivo).suffix or ".jpg"
    total = f"{gasto.total:.2f}".replace(".", ",") if gasto.total is not None else "sin-total"
    return f"{indice:03d}_{gasto.fecha or 'sin-fecha'}_{_slug(gasto.proveedor or '')}_{total}{extension}"


def generar_excel(gastos: list[Gasto], trimestre: str, nif: str | None) -> bytes:
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Gastos"
    hoja.append([f"Gastos {trimestre}" + (f" · NIF {nif}" if nif else "")])
    hoja.append([AVISO])
    hoja.append([titulo for titulo, _ in COLUMNAS])
    for celda in hoja[3]:
        celda.font = Font(bold=True)
    amarillo = PatternFill("solid", fgColor="F9EEDA")
    for i, gasto in enumerate(gastos, start=1):
        fila = []
        for _, campo in COLUMNAS:
            if campo == "_archivo_zip":
                fila.append(nombre_en_zip(gasto, i))
            elif campo == "iva_deducible":
                fila.append("Sí" if gasto.iva_deducible else "No")
            elif campo == "motivos":
                fila.append(gasto.motivos_texto())
            else:
                fila.append(getattr(gasto, campo))
        hoja.append(fila)
        if gasto.estado in ("dudoso", "respondido", "error"):
            for celda in hoja[hoja.max_row]:
                celda.fill = amarillo
    for indice, (titulo, _) in enumerate(COLUMNAS, start=1):
        hoja.column_dimensions[get_column_letter(indice)].width = max(12, len(titulo) + 2)

    resumen = libro.create_sheet("Resumen")
    resumen.append(["Resumen", trimestre])
    resumen.append([])
    resumen.append(["Categoría", "Nº", "Base (€)", "IVA soportado (€)", "IVA deducible (€)", "Total (€)"])
    for celda in resumen[3]:
        celda.font = Font(bold=True)
    por_categoria: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])
    for g in gastos:
        if g.estado == "descartado":
            continue
        fila = por_categoria[g.categoria or "otros"]
        fila[0] += 1
        fila[1] += g.base_total or 0.0
        fila[2] += g.cuota_total or 0.0
        fila[3] += g.cuota_deducible or 0.0
        fila[4] += g.total or 0.0
    for categoria in sorted(por_categoria):
        n, base, cuota, deducible, total = por_categoria[categoria]
        resumen.append([categoria, n, round(base, 2), round(cuota, 2), round(deducible, 2), round(total, 2)])
    totales = [sum(v[i] for v in por_categoria.values()) for i in range(5)]
    resumen.append(["TOTAL", totales[0], *(round(t, 2) for t in totales[1:])])
    for celda in resumen[resumen.max_row]:
        celda.font = Font(bold=True)
    resumen.append([])
    resumen.append([AVISO])

    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def generar_zip(gastos: list[Gasto], trimestre: str, nif: str | None) -> bytes:
    gastos = [g for g in gastos if g.estado != "descartado"]
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"gastos_{trimestre}.xlsx", generar_excel(gastos, trimestre, nif))
        for i, gasto in enumerate(gastos, start=1):
            ruta = Path(gasto.archivo)
            if ruta.exists():
                zf.write(ruta, f"tickets/{nombre_en_zip(gasto, i)}")
    return salida.getvalue()
