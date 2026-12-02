from datetime import date

from conftest import NIF_USUARIO, hacer_ticket
from recibos.reglas import evaluar, normalizar_nif, trimestre_de
from recibos.schema import LineaIVA

HOY = date(2026, 12, 2)


def test_factura_con_mi_nif_es_deducible():
    ev = evaluar(hacer_ticket(), NIF_USUARIO, HOY)
    assert ev.estado == "ok"
    assert ev.iva_deducible
    assert ev.cuota_deducible == 2.1
    assert ev.trimestre == "2026-T4"


def test_ticket_sin_nif_no_es_deducible_pero_se_guarda():
    ev = evaluar(hacer_ticket(tipo_documento="ticket", nif_receptor=None), NIF_USUARIO, HOY)
    assert ev.estado == "ok"
    assert not ev.iva_deducible
    assert ev.cuota_deducible == 0
    assert any("sin tu NIF" in m for m in ev.motivos)


def test_factura_a_nombre_de_otro_nif():
    ev = evaluar(hacer_ticket(nif_receptor="87654321X"), NIF_USUARIO, HOY)
    assert not ev.iva_deducible
    assert any("otro NIF" in m for m in ev.motivos)


def test_nif_con_formato_distinto_coincide():
    ev = evaluar(hacer_ticket(nif_receptor="ES 12.345.678-z"), NIF_USUARIO, HOY)
    assert ev.iva_deducible


def test_factura_pendiente_pregunta_si_esta_pagada():
    ev = evaluar(hacer_ticket(tipo_documento="factura_pendiente"), NIF_USUARIO, HOY)
    assert ev.estado == "dudoso"
    assert "pagada" in ev.preguntas[0]
    assert not ev.iva_deducible


def test_total_que_no_cuadra_es_dudoso():
    ev = evaluar(hacer_ticket(total=15.0), NIF_USUARIO, HOY)
    assert ev.estado == "dudoso"
    assert any("no cuadra" in m for m in ev.motivos)


def test_cuota_que_no_cuadra_con_su_base():
    lineas = [LineaIVA(tipo_iva=21, base_imponible=10.0, cuota_iva=5.0)]
    ev = evaluar(hacer_ticket(lineas_iva=lineas, total=15.0), NIF_USUARIO, HOY)
    assert any("cuota al 21 %" in m for m in ev.motivos)


def test_varios_tipos_de_iva_cuadran():
    lineas = [
        LineaIVA(tipo_iva=10, base_imponible=20.0, cuota_iva=2.0),
        LineaIVA(tipo_iva=21, base_imponible=10.0, cuota_iva=2.1),
    ]
    ev = evaluar(hacer_ticket(lineas_iva=lineas, total=34.1), NIF_USUARIO, HOY)
    assert ev.estado == "ok"
    assert ev.cuota_deducible == 4.1


def test_fecha_futura_o_ilegible():
    assert evaluar(hacer_ticket(fecha="2027-05-01"), NIF_USUARIO, HOY).estado == "dudoso"
    assert evaluar(hacer_ticket(fecha=None), NIF_USUARIO, HOY).estado == "dudoso"
    assert evaluar(hacer_ticket(fecha="31/12/2026"), NIF_USUARIO, HOY).trimestre is None


def test_dudas_de_la_ia_generan_pregunta():
    ev = evaluar(hacer_ticket(dudas=["el NIF del emisor está cortado"]), NIF_USUARIO, HOY)
    assert ev.estado == "dudoso"
    assert "NIF del emisor" in ev.preguntas[0]


def test_imagen_que_no_es_ticket_se_descarta():
    ev = evaluar(hacer_ticket(es_documento_de_gasto=False), NIF_USUARIO, HOY)
    assert ev.estado == "descartado"


def test_sin_nif_de_usuario_no_hay_deduccion():
    ev = evaluar(hacer_ticket(), None, HOY)
    assert not ev.iva_deducible


def test_normalizar_nif_y_trimestre():
    assert normalizar_nif(" es-b12.345.678 ") == "B12345678"
    assert normalizar_nif("") is None
    assert trimestre_de(date(2026, 3, 31)) == "2026-T1"
    assert trimestre_de(date(2026, 10, 1)) == "2026-T4"
