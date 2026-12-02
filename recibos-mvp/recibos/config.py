"""Configuración leída de variables de entorno (ver .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(nombre: str, defecto: str = "") -> str:
    return os.environ.get(nombre, defecto)


@dataclass
class Config:
    url_base_datos: str = field(default_factory=lambda: _env("DATABASE_URL", "sqlite:///recibos.db"))
    carpeta_archivos: str = field(default_factory=lambda: _env("CARPETA_ARCHIVOS", "archivos"))
    url_publica: str = field(default_factory=lambda: _env("URL_PUBLICA", "http://localhost:8000"))
    clave_secreta: str = field(default_factory=lambda: _env("CLAVE_SECRETA", "cambia-esto"))

    modelo: str = field(default_factory=lambda: _env("MODELO_IA", "claude-opus-5-5"))
    esfuerzo: str = field(default_factory=lambda: _env("ESFUERZO_IA", "low"))

    whatsapp_token: str = field(default_factory=lambda: _env("WHATSAPP_TOKEN"))
    whatsapp_phone_id: str = field(default_factory=lambda: _env("WHATSAPP_PHONE_ID"))
    whatsapp_verify_token: str = field(default_factory=lambda: _env("WHATSAPP_VERIFY_TOKEN"))
    whatsapp_app_secret: str = field(default_factory=lambda: _env("WHATSAPP_APP_SECRET"))
    whatsapp_version_api: str = field(default_factory=lambda: _env("WHATSAPP_API_VERSION", "v23.0"))

    email_dominio: str = field(default_factory=lambda: _env("EMAIL_DOMINIO", "tickets.example.com"))
    email_webhook_usuario: str = field(default_factory=lambda: _env("EMAIL_WEBHOOK_USUARIO"))
    email_webhook_clave: str = field(default_factory=lambda: _env("EMAIL_WEBHOOK_CLAVE"))

    stripe_clave: str = field(default_factory=lambda: _env("STRIPE_SECRET_KEY"))
    stripe_secreto_webhook: str = field(default_factory=lambda: _env("STRIPE_WEBHOOK_SECRET"))
    stripe_precio_basico: str = field(default_factory=lambda: _env("STRIPE_PRICE_BASICO"))
    stripe_precio_pro: str = field(default_factory=lambda: _env("STRIPE_PRICE_PRO"))
