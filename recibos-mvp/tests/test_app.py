import base64
import hashlib
import hmac
import io
import json
import zipfile
from datetime import date

from fastapi.testclient import TestClient

from conftest import ExtractorFalso, WhatsAppFalso, imagen_png
from recibos.app import crear_app, trimestre_a_exportar
from recibos.config import Config
from recibos.db import Usuario, crear_sesiones
from recibos.pagos import aplicar_evento


def _config(tmp_path) -> Config:
    return Config(
        url_base_datos=f"sqlite:///{tmp_path / 'app.db'}",
        carpeta_archivos=str(tmp_path / "archivos"),
        url_publica="https://recibos.test",
        clave_secreta="clave-test",
        whatsapp_verify_token="verifica",
        whatsapp_app_secret="secreto-app",
        email_dominio="tickets.test",
        email_webhook_usuario="postmark",
        email_webhook_clave="clave-email",
        stripe_precio_basico="price_basico",
        stripe_precio_pro="price_pro",
    )


def _post_whatsapp(cliente, mensajes):
    cuerpo = json.dumps({"entry": [{"changes": [{"value": {"messages": mensajes}}]}]}).encode()
    firma = "sha256=" + hmac.new(b"secreto-app", cuerpo, hashlib.sha256).hexdigest()
    return cliente.post("/webhooks/whatsapp", content=cuerpo, headers={"X-Hub-Signature-256": firma})


def test_trimestre_a_exportar():
    assert trimestre_a_exportar(date(2026, 12, 2)) == "2026-T4"
    assert trimestre_a_exportar(date(2027, 1, 15)) == "2026-T4"
    assert trimestre_a_exportar(date(2027, 1, 31)) == "2027-T1"
    assert trimestre_a_exportar(date(2027, 4, 10)) == "2027-T1"


def test_verificacion_del_webhook(tmp_path):
    cliente = TestClient(crear_app(_config(tmp_path), ExtractorFalso(), WhatsAppFalso()))
    ok = cliente.get("/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "verifica", "hub.challenge": "42"})
    assert ok.status_code == 200 and ok.text == "42"
    mal = cliente.get("/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "x", "hub.challenge": "42"})
    assert mal.status_code == 403


def test_flujo_completo_por_whatsapp(tmp_path):
    wa = WhatsAppFalso(archivos={"img1": (imagen_png(), "image/png")})
    config = _config(tmp_path)
    cliente = TestClient(crear_app(config, ExtractorFalso(), wa))

    assert cliente.post("/webhooks/whatsapp", content=b"{}", headers={"X-Hub-Signature-256": "sha256=mal"}).status_code == 401

    # Primer mensaje: alta automática y bienvenida.
    assert _post_whatsapp(cliente, [{"from": "34600", "id": "a", "type": "text", "text": {"body": "hola"}}]).status_code == 200
    assert "Envíame una foto" in wa.enviados[-1][1]

    _post_whatsapp(cliente, [{"from": "34600", "id": "b", "type": "text", "text": {"body": "NIF 12345678Z"}}])
    assert "Guardado tu NIF" in wa.enviados[-1][1]

    _post_whatsapp(cliente, [{"from": "34600", "id": "c", "type": "image", "image": {"id": "img1", "mime_type": "image/png"}}])
    assert "Guardado: Papelería López" in wa.enviados[-1][1]

    # Reintento de Meta con el mismo id: no se procesa otra vez.
    n = len(wa.enviados)
    _post_whatsapp(cliente, [{"from": "34600", "id": "c", "type": "image", "image": {"id": "img1", "mime_type": "image/png"}}])
    assert len(wa.enviados) == n

    # Plan de pago y exportación.
    Sesiones = crear_sesiones(config.url_base_datos)
    with Sesiones() as s:
        u = s.query(Usuario).one()
        u.plan = "basico"
        s.commit()
    _post_whatsapp(cliente, [{"from": "34600", "id": "d", "type": "text", "text": {"body": "EXPORTAR"}}])
    enlace = wa.enviados[-1][1].split("\n")[-1]
    assert enlace.startswith("https://recibos.test/exportar/")
    # El enlace es del trimestre en curso; el gasto de prueba es de 2026-T4.
    zip_resp = cliente.get(enlace.removeprefix("https://recibos.test"))
    assert zip_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        assert any(n.endswith(".xlsx") for n in zf.namelist())

    assert cliente.get("/exportar/token-falso").status_code == 403


def test_webhook_de_email(tmp_path):
    wa = WhatsAppFalso()
    config = _config(tmp_path)
    cliente = TestClient(crear_app(config, ExtractorFalso(), wa))
    Sesiones = crear_sesiones(config.url_base_datos)
    with Sesiones() as s:
        s.add(Usuario(telefono="34611", email_alias="ab12cd34", nif="12345678Z"))
        s.commit()
    carga = {
        "From": "x@example.com",
        "ToFull": [{"Email": "ab12cd34@tickets.test"}],
        "Attachments": [{"Name": "t.png", "ContentType": "image/png", "Content": base64.b64encode(imagen_png()).decode()}],
    }
    assert cliente.post("/webhooks/email", json=carga).status_code == 401
    auth = "Basic " + base64.b64encode(b"postmark:clave-email").decode()
    assert cliente.post("/webhooks/email", json=carga, headers={"Authorization": auth}).status_code == 200
    assert wa.enviados[-1][0] == "34611"
    assert "Desde tu email" in wa.enviados[-1][1]


def test_eventos_de_stripe_cambian_el_plan(sesion):
    config = Config(stripe_precio_basico="price_basico", stripe_precio_pro="price_pro")
    u = Usuario(telefono="34622")
    sesion.add(u)
    sesion.commit()
    evento = {"type": "checkout.session.completed", "data": {"object": {
        "client_reference_id": str(u.id), "customer": "cus_1", "metadata": {"plan": "pro"}}}}
    assert aplicar_evento(sesion, config, evento) == "pro"
    cambio = {"type": "customer.subscription.updated", "data": {"object": {
        "customer": "cus_1", "status": "active", "items": {"data": [{"price": {"id": "price_basico"}}]}}}}
    assert aplicar_evento(sesion, config, cambio) == "basico"
    baja = {"type": "customer.subscription.deleted", "data": {"object": {"customer": "cus_1"}}}
    assert aplicar_evento(sesion, config, baja) == "gratis"
