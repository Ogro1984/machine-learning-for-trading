import base64
import io
from types import SimpleNamespace

from PIL import Image

from conftest import hacer_ticket, imagen_png
from recibos.extractor import ExtractorClaude, coste_usd, preparar_imagen


class ClienteFalso:
    def __init__(self, stop_reason="end_turn", ticket=None):
        self.peticiones = []
        self.stop_reason = stop_reason
        self.ticket = ticket
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kwargs):
        self.peticiones.append(kwargs)
        return SimpleNamespace(
            model=kwargs["model"],
            stop_reason=self.stop_reason,
            parsed_output=self.ticket,
            usage=SimpleNamespace(
                input_tokens=1000, cache_creation_input_tokens=500, cache_read_input_tokens=0, output_tokens=300
            ),
        )


def test_preparar_imagen_reduce_y_convierte_a_jpeg():
    grande = imagen_png(tam=(4000, 3000))
    jpeg, mime = preparar_imagen(grande)
    assert mime == "image/jpeg"
    assert max(Image.open(io.BytesIO(jpeg)).size) == 1568


def test_peticion_y_resultado():
    cliente = ClienteFalso(ticket=hacer_ticket())
    resultado = ExtractorClaude(cliente=cliente).extraer(imagen_png(), "image/png")
    p = cliente.peticiones[0]
    assert p["model"] == "claude-opus-5-5"
    assert p["output_config"] == {"effort": "low"}
    assert p["fallbacks"] == "default" and p["betas"] == ["server-side-fallback-2026-07-01"]
    assert p["system"][0]["cache_control"] == {"type": "ephemeral"}
    imagen = p["messages"][0]["content"][0]
    assert imagen["type"] == "image" and imagen["source"]["media_type"] == "image/jpeg"
    base64.standard_b64decode(imagen["source"]["data"])
    assert resultado.ticket.proveedor == "Papelería López S.L."
    assert resultado.tokens_entrada == 1500 and resultado.tokens_salida == 300
    assert abs(resultado.coste_usd - (1500 * 4 + 300 * 20) / 1e6) < 1e-9


def test_pdf_va_como_documento_y_haiku_sin_fallback():
    cliente = ClienteFalso(ticket=hacer_ticket())
    ExtractorClaude(modelo="claude-haiku-5-5", cliente=cliente).extraer(b"%PDF-1.4 ...", "application/pdf")
    p = cliente.peticiones[0]
    assert p["messages"][0]["content"][0]["type"] == "document"
    assert "fallbacks" not in p


def test_rechazo_y_archivo_ilegible():
    r = ExtractorClaude(cliente=ClienteFalso(stop_reason="refusal")).extraer(imagen_png(), "image/png")
    assert r.rechazado and r.ticket is None
    r2 = ExtractorClaude(cliente=ClienteFalso()).extraer(b"no es una imagen", "image/jpeg")
    assert r2.error.startswith("No se pudo leer")


def test_coste():
    assert coste_usd("claude-haiku-5-5", 1_000_000, 0, 0) == 0.10
    assert coste_usd("modelo-desconocido", 100, 100, 0) == 0.0
