import base64
import hashlib
import hmac
import io
import zipfile

from openpyxl import load_workbook

from conftest import ExtractorFalso, imagen_png
from recibos import enlaces
from recibos.db import Usuario
from recibos.email_entrada import alias_desde_direccion, leer_correo
from recibos.exportar import generar_zip
from recibos.procesar import procesar_documento
from recibos.whatsapp import firma_valida, leer_mensajes


def test_firma_whatsapp():
    cuerpo = b'{"a":1}'
    firma = "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
    assert firma_valida(cuerpo, firma, "secreto")
    assert not firma_valida(cuerpo, firma, "otro")
    assert not firma_valida(cuerpo, None, "secreto")
    assert not firma_valida(cuerpo, firma, "")


def test_leer_mensajes_whatsapp():
    carga = {
        "entry": [{"changes": [{"value": {"messages": [
            {"from": "34600", "id": "m1", "type": "image", "image": {"id": "img1", "mime_type": "image/jpeg"}},
            {"from": "34600", "id": "m2", "type": "text", "text": {"body": "EXPORTAR"}},
            {"from": "34600", "id": "m3", "type": "document", "document": {"id": "d1", "mime_type": "application/pdf"}},
            {"from": "34600", "id": "m4", "type": "sticker"},
        ]}}]}]
    }
    m = leer_mensajes(carga)
    assert [x.tipo for x in m] == ["image", "text", "document", "otro"]
    assert m[0].media_id == "img1" and m[1].texto == "EXPORTAR" and m[2].tipo_mime == "application/pdf"
    assert leer_mensajes({"entry": [{"changes": [{"value": {"statuses": []}}]}]}) == []


def test_alias_email():
    assert alias_desde_direccion("ab12cd34@tickets.ejemplo.com", "tickets.ejemplo.com") == "ab12cd34"
    assert alias_desde_direccion("Tickets+AB12@tickets.ejemplo.com", "tickets.ejemplo.com") == "ab12"
    assert alias_desde_direccion("ab12@otro.com", "tickets.ejemplo.com") is None


def test_leer_correo_postmark():
    carga = {
        "From": "autonomo@example.com",
        "ToFull": [{"Email": "ab12cd34@tickets.ejemplo.com"}],
        "Attachments": [
            {"Name": "ticket.png", "ContentType": "image/png", "Content": base64.b64encode(imagen_png()).decode()},
            {"Name": "roto.png", "ContentType": "image/png", "Content": "%%%no-base64%%%"},
        ],
    }
    correo = leer_correo(carga, "tickets.ejemplo.com")
    assert correo.alias == "ab12cd34"
    assert len(correo.adjuntos) == 1 and correo.adjuntos[0].tipo_mime == "image/png"


def test_enlaces_firmados():
    token = enlaces.firmar("exp:1:2026-T4", "clave", ahora=1000)
    assert enlaces.verificar(token, "clave", ahora=1001) == "exp:1:2026-T4"
    assert enlaces.verificar(token, "otra-clave", ahora=1001) is None
    assert enlaces.verificar(token, "clave", ahora=1000 + enlaces.CADUCIDAD_SEGUNDOS + 1) is None
    assert enlaces.verificar("basura", "clave") is None


def test_paquete_zip_para_la_gestoria(sesion, tmp_path):
    u = Usuario(telefono="34600", nif="12345678Z", plan="basico")
    sesion.add(u)
    sesion.commit()
    gastos = [
        procesar_documento(sesion, u, imagen_png(color=(i, 2, 3)), "image/png", "whatsapp", ExtractorFalso(), tmp_path).gasto
        for i in range(3)
    ]
    contenido = generar_zip(gastos, "2026-T4", u.nif)
    with zipfile.ZipFile(io.BytesIO(contenido)) as zf:
        nombres = zf.namelist()
        assert "gastos_2026-T4.xlsx" in nombres
        assert sum(n.startswith("tickets/") for n in nombres) == 3
        assert "tickets/001_2026-11-12_Papeleria-Lopez-S-L_12,10.png" in nombres
        libro = load_workbook(io.BytesIO(zf.read("gastos_2026-T4.xlsx")))
    hoja = libro["Gastos"]
    assert hoja.max_row == 3 + 3  # título, aviso, cabecera + 3 gastos
    resumen = libro["Resumen"]
    fila_total = next(r for r in resumen.iter_rows(values_only=True) if r and r[0] == "TOTAL")
    assert fila_total[1] == 3 and fila_total[4] == 6.3
