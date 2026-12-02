"""Genera tickets sintéticos (imágenes + etiquetas) para probar el flujo de punta a punta.

No sustituyen a los 200 tickets reales de la semana 1: sirven para comprobar
que la API, la caché y el informe funcionan antes de gastar en un lote grande.

    python scripts/generar_tickets_prueba.py --salida datos/prueba
"""

from __future__ import annotations

import argparse
import csv
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TICKETS = [
    dict(archivo="01_supermercado.png", tipo_documento="ticket", fecha="2026-11-03", proveedor="Supermercados Sol S.A.",
         nif_emisor="A28000000", nif_receptor="", lineas=[(10, 18.18, 1.82)], total=20.00, categoria="dietas",
         titulo="SUPERMERCADOS SOL S.A.", extra=["Pan, agua, fruta"]),
    dict(archivo="02_papeleria_factura.png", tipo_documento="factura_simplificada_con_nif", fecha="2026-11-12",
         proveedor="Papelería López S.L.", nif_emisor="B12345678", nif_receptor="12345678Z",
         lineas=[(21, 10.00, 2.10)], total=12.10, categoria="material_oficina",
         titulo="PAPELERIA LOPEZ S.L.", extra=["Cliente: NIF 12345678Z", "C/ Mayor 1, Madrid", "Folios y bolígrafos"]),
    dict(archivo="03_gasolinera.png", tipo_documento="ticket", fecha="2026-10-21", proveedor="Estación Norte S.L.",
         nif_emisor="B87654321", nif_receptor="", lineas=[(21, 41.32, 8.68)], total=50.00, categoria="combustible",
         titulo="ESTACION NORTE S.L.", extra=["Gasóleo A 31,25 L"]),
    dict(archivo="04_software.png", tipo_documento="factura_completa", fecha="2026-12-01", proveedor="Nube Diseño S.L.",
         nif_emisor="B11223344", nif_receptor="12345678Z", lineas=[(21, 24.79, 5.21)], total=30.00,
         categoria="software_suscripciones", titulo="NUBE DISENO S.L. - FACTURA F-2026-118",
         extra=["Cliente: Ana Ruiz, NIF 12345678Z", "Suscripción mensual"]),
    dict(archivo="05_restaurante_dos_ivas.png", tipo_documento="ticket", fecha="2026-11-28", proveedor="Bar La Plaza",
         nif_emisor="B55667788", nif_receptor="", lineas=[(10, 30.00, 3.00), (21, 5.00, 1.05)], total=39.05,
         categoria="dietas", titulo="BAR LA PLAZA", extra=["Menú del día x2", "Botella de vino"]),
]

COLUMNAS = ["archivo", "es_documento_de_gasto", "tipo_documento", "fecha", "proveedor", "nif_emisor",
            "nif_receptor", "base_total", "cuota_total", "total", "categoria"]


def euros(x: float) -> str:
    return f"{x:.2f}".replace(".", ",") + " EUR"


def dibujar(t: dict, destino: Path) -> None:
    alto = 520 + 30 * (len(t["extra"]) + len(t["lineas"]))
    imagen = Image.new("RGB", (480, alto), "white")
    d = ImageDraw.Draw(imagen)
    fuente = ImageFont.load_default(size=18)
    a, m, dia = t["fecha"].split("-")
    lineas = [t["titulo"], f"NIF: {t['nif_emisor']}", f"Fecha: {dia}/{m}/{a}", "-" * 40, *t["extra"], "-" * 40]
    for tipo, base, cuota in t["lineas"]:
        lineas.append(f"Base {tipo}%: {euros(base)}  IVA: {euros(cuota)}")
    lineas += ["-" * 40, f"TOTAL: {euros(t['total'])}", "", "Gracias por su visita"]
    y = 30
    for texto in lineas:
        # La fuente por defecto no trae tildes: muchas impresoras de tickets tampoco.
        texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
        d.text((24, y), texto, fill="black", font=fuente)
        y += 30
    imagen.save(destino)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", type=Path, default=Path("datos/prueba"))
    args = parser.parse_args()
    carpeta = args.salida / "tickets"
    carpeta.mkdir(parents=True, exist_ok=True)
    with (args.salida / "etiquetas.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for t in TICKETS:
            dibujar(t, carpeta / t["archivo"])
            w.writerow({
                "archivo": t["archivo"], "es_documento_de_gasto": "si", "tipo_documento": t["tipo_documento"],
                "fecha": t["fecha"], "proveedor": t["proveedor"], "nif_emisor": t["nif_emisor"],
                "nif_receptor": t["nif_receptor"], "base_total": f"{sum(l[1] for l in t['lineas']):.2f}",
                "cuota_total": f"{sum(l[2] for l in t['lineas']):.2f}", "total": f"{t['total']:.2f}",
                "categoria": t["categoria"],
            })
    print(f"{len(TICKETS)} tickets en {carpeta} y etiquetas en {args.salida / 'etiquetas.csv'}")


if __name__ == "__main__":
    main()
