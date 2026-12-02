import csv

from conftest import ExtractorFalso, hacer_ticket, imagen_png
from recibos.evaluacion import (
    COLUMNAS,
    ExtraccionEnCache,
    comparar,
    fila_desde_ticket,
    informe_markdown,
    leer_etiquetas,
    listar_tickets,
    medir,
)


def test_comparar_campos():
    assert comparar("total", "12,10", "12.1")
    assert comparar("total", "1.234,56", 1234.56)
    assert not comparar("total", "12.10", "12.20")
    assert comparar("total", "", None)
    assert comparar("nif_emisor", "B-12345678", "b12345678")
    assert comparar("proveedor", "Papelería López", "PAPELERIA LOPEZ S.L.")
    assert not comparar("proveedor", "Mercadona", "Carrefour")
    assert comparar("fecha", "2026-11-12", "2026-11-12")
    assert not comparar("fecha", "2026-11-12", "2026-12-11")
    assert comparar("es_documento_de_gasto", "sí", "si")


def _preparar(tmp_path, n=3):
    carpeta = tmp_path / "tickets"
    carpeta.mkdir()
    for i in range(n):
        (carpeta / f"t{i}.png").write_bytes(imagen_png(color=(i * 40, 0, 0)))
    etiquetas = tmp_path / "etiquetas.csv"
    with etiquetas.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        for i in range(n):
            fila = fila_desde_ticket(f"t{i}.png", hacer_ticket())
            if i == 0:
                fila["total"] = "99.99"  # etiqueta distinta: un error en un campo crítico
            w.writerow(fila)
    return carpeta, etiquetas


def test_medir_y_cache(tmp_path):
    carpeta, etiquetas = _preparar(tmp_path)
    falso = ExtractorFalso()
    cache = ExtraccionEnCache(falso, tmp_path / "cache")

    informe = medir(listar_tickets(carpeta), leer_etiquetas(etiquetas), cache.extraer)
    assert informe.n == 3
    assert informe.aciertos["fecha"] == 3
    assert informe.aciertos["total"] == 2
    assert informe.criticos_todos_bien == 2
    assert informe.llamadas_api == 3
    assert falso.llamadas == 3

    # Segunda medida: todo sale de la caché, sin llamadas ni coste.
    informe2 = medir(listar_tickets(carpeta), leer_etiquetas(etiquetas), cache.extraer)
    assert falso.llamadas == 3
    assert informe2.llamadas_api == 0
    assert informe2.coste_usd == 0

    texto = informe_markdown(informe, "falso", "low", "abc")
    assert "66.7%" in texto
    assert "| t0.png | total | 99.99 | 12.10 |" in texto


def test_no_guarda_en_cache_los_fallos(tmp_path):
    carpeta, _ = _preparar(tmp_path, n=1)
    falso = ExtractorFalso(error="sin conexión")
    cache = ExtraccionEnCache(falso, tmp_path / "cache")
    cache.extraer(next(carpeta.iterdir()))
    cache.extraer(next(carpeta.iterdir()))
    assert falso.llamadas == 2
