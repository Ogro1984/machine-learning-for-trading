from conftest import NIF_USUARIO, ExtractorFalso, hacer_ticket, imagen_png
from recibos.db import Gasto, Usuario
from recibos.procesar import euros, procesar_documento, procesar_texto


def _usuario(sesion, **kw):
    u = Usuario(telefono="34600000000", nif=NIF_USUARIO, **kw)
    sesion.add(u)
    sesion.commit()
    return u


def _enlaces():
    return (lambda u: "https://x/exportar/tok", lambda u: "https://x/planes/tok")


def test_euros():
    assert euros(1234.5) == "1.234,50 €"
    assert euros(None) == "?"


def test_ticket_se_guarda_y_confirma(sesion, tmp_path):
    u = _usuario(sesion)
    r = procesar_documento(sesion, u, imagen_png(), "image/png", "whatsapp", ExtractorFalso(), tmp_path)
    assert r.gasto.estado == "ok"
    assert r.gasto.trimestre == "2026-T4"
    assert r.gasto.iva_deducible
    assert "Papelería López" in r.texto and "12,10 €" in r.texto and "IVA deducible: 2,10 €" in r.texto


def test_duplicado_no_se_cuenta_dos_veces(sesion, tmp_path):
    u = _usuario(sesion)
    ext = ExtractorFalso()
    procesar_documento(sesion, u, imagen_png(), "image/png", "whatsapp", ext, tmp_path)
    r = procesar_documento(sesion, u, imagen_png(), "image/png", "whatsapp", ext, tmp_path)
    assert "ya lo tenía" in r.texto
    assert ext.llamadas == 1
    assert sesion.query(Gasto).count() == 1


def test_limite_del_plan_gratis(sesion, tmp_path):
    u = _usuario(sesion)
    ext = ExtractorFalso()
    for i in range(10):
        procesar_documento(sesion, u, imagen_png(color=(i, 0, 0)), "image/png", "whatsapp", ext, tmp_path)
    r = procesar_documento(sesion, u, imagen_png(color=(99, 0, 0)), "image/png", "whatsapp", ext, tmp_path)
    assert "recibos gratis" in r.texto
    assert ext.llamadas == 10


def test_plan_de_pago_permite_extras(sesion, tmp_path):
    u = _usuario(sesion, plan="basico")
    ext = ExtractorFalso()
    for i in range(61):
        r = procesar_documento(sesion, u, imagen_png(color=(i, 1, 0)), "image/png", "whatsapp", ext, tmp_path)
    assert r.gasto.extra
    assert "Recibo extra" in r.texto


def test_error_de_extraccion(sesion, tmp_path):
    u = _usuario(sesion)
    r = procesar_documento(sesion, u, imagen_png(), "image/png", "whatsapp", ExtractorFalso(error="caída"), tmp_path)
    assert r.gasto.estado == "error"
    assert "No he podido leer" in r.texto


def test_formato_no_admitido(sesion, tmp_path):
    u = _usuario(sesion)
    r = procesar_documento(sesion, u, b"x", "image/heic", "whatsapp", ExtractorFalso(), tmp_path)
    assert "formato" in r.texto


def test_textos_nif_exportar_planes(sesion):
    u = _usuario(sesion)
    u.nif = None
    exp, planes = _enlaces()
    assert "Guardado tu NIF 12345678Z" in procesar_texto(sesion, u, "NIF 12345678-z", exp, planes)
    assert u.nif == "12345678Z"
    assert "no parece válido" in procesar_texto(sesion, u, "NIF hola", exp, planes)
    assert "planes de pago" in procesar_texto(sesion, u, "exportar", exp, planes)
    u.plan = "basico"
    assert "https://x/exportar/tok" in procesar_texto(sesion, u, "EXPORTAR", exp, planes)
    assert "https://x/planes/tok" in procesar_texto(sesion, u, "planes", exp, planes)


def test_respuesta_a_un_ticket_dudoso(sesion, tmp_path):
    u = _usuario(sesion)
    ext = ExtractorFalso(ticket=hacer_ticket(tipo_documento="factura_pendiente"))
    r = procesar_documento(sesion, u, imagen_png(), "image/png", "whatsapp", ext, tmp_path)
    assert r.gasto.estado == "dudoso"
    assert "pagada" in r.texto
    exp, planes = _enlaces()
    assert "lo anoto" in procesar_texto(sesion, u, "Sí, pagada el día 15", exp, planes)
    sesion.refresh(r.gasto)
    assert r.gasto.estado == "respondido"
    assert r.gasto.nota_usuario == "Sí, pagada el día 15"
