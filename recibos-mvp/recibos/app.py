"""API web: webhooks de WhatsApp, email y Stripe, y descarga del paquete trimestral.

Arranque local:  uvicorn recibos.app:crear_app --factory --reload
"""

from __future__ import annotations

import base64
import hmac
import json
import logging
from collections import OrderedDict
from datetime import date
from pathlib import Path
from typing import Optional

import stripe
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from sqlalchemy import select

from recibos import enlaces, exportar, pagos
from recibos.config import Config
from recibos.db import Gasto, Usuario, crear_sesiones
from recibos.email_entrada import leer_correo
from recibos.extractor import Extractor, ExtractorClaude
from recibos.procesar import procesar_documento, procesar_texto
from recibos.whatsapp import ClienteWhatsApp, MensajeEntrante, firma_valida, leer_mensajes

log = logging.getLogger("recibos")

BIENVENIDA = (
    "Hola. Envíame una foto de cada ticket o factura y la guardo para tu gestoría.\n"
    "Para saber qué IVA puedes deducir, escríbeme tu NIF así: NIF 12345678Z\n"
    "Tienes 10 recibos gratis al mes. Contenido orientativo, no es asesoramiento fiscal."
)


def trimestre_a_exportar(hoy: date) -> str:
    """El trimestre en curso, o el anterior durante el plazo de presentación (días 1-30 del trimestre)."""
    t = (hoy.month - 1) // 3 + 1
    if hoy.month in (1, 4, 7, 10) and hoy.day <= 30:
        return f"{hoy.year - 1}-T4" if t == 1 else f"{hoy.year}-T{t - 1}"
    return f"{hoy.year}-T{t}"


class IdsVistos:
    """Meta reintenta los webhooks: recuerda los últimos mensajes ya atendidos."""

    def __init__(self, maximo: int = 5000):
        self.maximo = maximo
        self._ids: OrderedDict[str, None] = OrderedDict()

    def nuevo(self, id_: Optional[str]) -> bool:
        if not id_:
            return True
        if id_ in self._ids:
            return False
        self._ids[id_] = None
        if len(self._ids) > self.maximo:
            self._ids.popitem(last=False)
        return True


def crear_app(
    config: Optional[Config] = None,
    extractor: Optional[Extractor] = None,
    whatsapp: Optional[ClienteWhatsApp] = None,
) -> FastAPI:
    config = config or Config()
    Sesiones = crear_sesiones(config.url_base_datos)
    carpeta = Path(config.carpeta_archivos)
    vistos = IdsVistos()
    app = FastAPI(title="Recibos MVP")

    def obtener_extractor() -> Extractor:
        nonlocal extractor
        if extractor is None:
            extractor = ExtractorClaude(modelo=config.modelo, esfuerzo=config.esfuerzo)
        return extractor

    def obtener_whatsapp() -> ClienteWhatsApp:
        nonlocal whatsapp
        if whatsapp is None:
            whatsapp = ClienteWhatsApp(config.whatsapp_token, config.whatsapp_phone_id, config.whatsapp_version_api)
        return whatsapp

    def enlace_exportar(usuario: Usuario) -> str:
        trimestre = trimestre_a_exportar(date.today())
        token = enlaces.firmar(f"exp:{usuario.id}:{trimestre}", config.clave_secreta)
        return f"{config.url_publica}/exportar/{token}"

    def enlace_planes(usuario: Usuario) -> str:
        token = enlaces.firmar(f"plan:{usuario.id}", config.clave_secreta)
        return f"{config.url_publica}/planes/{token}?plan=basico"

    # ------------------------------------------------------------ WhatsApp

    def atender_whatsapp(mensaje: MensajeEntrante) -> None:
        cliente = obtener_whatsapp()
        with Sesiones() as sesion:
            usuario = sesion.scalar(select(Usuario).where(Usuario.telefono == mensaje.telefono))
            nuevo = usuario is None
            if nuevo:
                usuario = Usuario(telefono=mensaje.telefono)
                sesion.add(usuario)
                sesion.commit()
                cliente.enviar_texto(mensaje.telefono, BIENVENIDA)
            try:
                if mensaje.tipo in ("image", "document") and mensaje.media_id:
                    contenido, mime = cliente.descargar(mensaje.media_id)
                    respuesta = procesar_documento(
                        sesion, usuario, contenido, mensaje.tipo_mime or mime, "whatsapp",
                        obtener_extractor(), carpeta,
                    ).texto
                elif mensaje.tipo == "text":
                    if nuevo:
                        return  # ya recibió la bienvenida
                    respuesta = procesar_texto(sesion, usuario, mensaje.texto or "", enlace_exportar, enlace_planes)
                else:
                    respuesta = "Solo leo fotos, PDF y mensajes de texto."
            except Exception:
                log.exception("Error atendiendo un mensaje de WhatsApp")
                respuesta = "Ha habido un error con este mensaje. Lo reviso y te escribo."
            cliente.enviar_texto(mensaje.telefono, respuesta)

    @app.get("/webhooks/whatsapp", response_class=PlainTextResponse)
    def verificar_whatsapp(request: Request) -> str:
        p = request.query_params
        if p.get("hub.mode") == "subscribe" and config.whatsapp_verify_token and hmac.compare_digest(
            p.get("hub.verify_token", ""), config.whatsapp_verify_token
        ):
            return p.get("hub.challenge", "")
        raise HTTPException(403)

    @app.post("/webhooks/whatsapp")
    async def recibir_whatsapp(request: Request, tareas: BackgroundTasks) -> dict:
        cuerpo = await request.body()
        if not firma_valida(cuerpo, request.headers.get("X-Hub-Signature-256"), config.whatsapp_app_secret):
            raise HTTPException(401)
        for mensaje in leer_mensajes(json.loads(cuerpo)):
            if vistos.nuevo(mensaje.id_mensaje):
                tareas.add_task(atender_whatsapp, mensaje)
        return {"ok": True}  # responder rápido: Meta reintenta si tardamos

    # --------------------------------------------------------------- Email

    def atender_email(carga: dict) -> None:
        correo = leer_correo(carga, config.email_dominio)
        if not correo.alias:
            return
        with Sesiones() as sesion:
            usuario = sesion.scalar(select(Usuario).where(Usuario.email_alias == correo.alias))
            if usuario is None:
                log.info("Correo para un alias desconocido")
                return
            respuestas = [
                procesar_documento(sesion, usuario, a.contenido, a.tipo_mime, "email", obtener_extractor(), carpeta).texto
                for a in correo.adjuntos
            ]
            if usuario.telefono and respuestas:
                obtener_whatsapp().enviar_texto(usuario.telefono, "Desde tu email:\n\n" + "\n\n".join(respuestas))

    @app.post("/webhooks/email")
    async def recibir_email(request: Request, tareas: BackgroundTasks) -> dict:
        esperado = base64.b64encode(f"{config.email_webhook_usuario}:{config.email_webhook_clave}".encode()).decode()
        cabecera = request.headers.get("Authorization", "")
        if not config.email_webhook_clave or not hmac.compare_digest(cabecera, f"Basic {esperado}"):
            raise HTTPException(401)
        tareas.add_task(atender_email, await request.json())
        return {"ok": True}

    # -------------------------------------------------------------- Stripe

    @app.post("/webhooks/stripe")
    async def recibir_stripe(request: Request) -> dict:
        cuerpo = await request.body()
        try:
            evento = stripe.Webhook.construct_event(
                cuerpo, request.headers.get("Stripe-Signature", ""), config.stripe_secreto_webhook
            )
        except (ValueError, stripe.SignatureVerificationError):
            raise HTTPException(400)
        with Sesiones() as sesion:
            pagos.aplicar_evento(sesion, config, evento.to_dict() if hasattr(evento, "to_dict") else evento)
        return {"ok": True}

    @app.get("/planes/{token}")
    def activar_plan(token: str, plan: str = "basico") -> RedirectResponse:
        datos = enlaces.verificar(token, config.clave_secreta)
        if not datos or not datos.startswith("plan:"):
            raise HTTPException(403, "Enlace caducado. Escribe PLANES en WhatsApp para recibir otro.")
        with Sesiones() as sesion:
            usuario = sesion.get(Usuario, int(datos.split(":")[1]))
            if usuario is None:
                raise HTTPException(404)
            return RedirectResponse(pagos.crear_checkout(config, usuario, plan), status_code=303)

    # ------------------------------------------------------------ Exportar

    @app.get("/exportar/{token}")
    def descargar_paquete(token: str) -> Response:
        datos = enlaces.verificar(token, config.clave_secreta)
        if not datos or not datos.startswith("exp:"):
            raise HTTPException(403, "Enlace caducado. Escribe EXPORTAR en WhatsApp para recibir otro.")
        _, usuario_id, trimestre = datos.split(":")
        with Sesiones() as sesion:
            usuario = sesion.get(Usuario, int(usuario_id))
            if usuario is None:
                raise HTTPException(404)
            gastos = list(
                sesion.scalars(
                    select(Gasto)
                    .where(Gasto.usuario_id == usuario.id, Gasto.trimestre == trimestre)
                    .order_by(Gasto.fecha)
                )
            )
            contenido = exportar.generar_zip(gastos, trimestre, usuario.nif)
        return Response(
            contenido,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="gastos_{trimestre}.zip"'},
        )

    @app.get("/health")
    def salud() -> dict:
        return {"ok": True}

    @app.get("/gracias", response_class=PlainTextResponse)
    def gracias() -> str:
        return "Plan activado. Vuelve a WhatsApp y sigue enviando tus tickets."

    return app
