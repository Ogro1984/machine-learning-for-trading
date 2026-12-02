"""Suscripciones con Stripe Billing: Checkout para dar de alta y webhooks para el plan."""

from __future__ import annotations

from typing import Optional

import stripe
from sqlalchemy import select
from sqlalchemy.orm import Session

from recibos.config import Config
from recibos.db import Usuario


def precio_de_plan(config: Config, plan: str) -> Optional[str]:
    return {"basico": config.stripe_precio_basico, "pro": config.stripe_precio_pro}.get(plan)


def plan_de_precio(config: Config, precio_id: str) -> Optional[str]:
    return {config.stripe_precio_basico: "basico", config.stripe_precio_pro: "pro"}.get(precio_id)


def crear_checkout(config: Config, usuario: Usuario, plan: str) -> str:
    """Devuelve la URL de pago de Stripe para ese plan (prueba gratis de 14 días)."""
    precio = precio_de_plan(config, plan)
    if not precio:
        raise ValueError(f"Plan desconocido: {plan}")
    sesion = stripe.checkout.Session.create(
        api_key=config.stripe_clave,
        mode="subscription",
        line_items=[{"price": precio, "quantity": 1}],
        subscription_data={"trial_period_days": 14, "metadata": {"usuario_id": str(usuario.id)}},
        client_reference_id=str(usuario.id),
        customer=usuario.stripe_cliente_id or None,
        automatic_tax={"enabled": True},
        tax_id_collection={"enabled": True},
        success_url=f"{config.url_publica}/gracias",
        cancel_url=f"{config.url_publica}/",
        metadata={"usuario_id": str(usuario.id), "plan": plan},
    )
    return sesion.url


def aplicar_evento(sesion: Session, config: Config, evento: dict) -> Optional[str]:
    """Actualiza el plan del usuario según el evento de Stripe. Devuelve el plan nuevo."""
    tipo = evento["type"]
    objeto = evento["data"]["object"]

    if tipo == "checkout.session.completed":
        usuario = sesion.get(Usuario, int(objeto.get("client_reference_id") or 0))
        if usuario is None:
            return None
        usuario.stripe_cliente_id = objeto.get("customer")
        usuario.plan = (objeto.get("metadata") or {}).get("plan", "basico")
        sesion.commit()
        return usuario.plan

    if tipo in ("customer.subscription.updated", "customer.subscription.deleted"):
        usuario = sesion.scalar(select(Usuario).where(Usuario.stripe_cliente_id == objeto.get("customer")))
        if usuario is None:
            return None
        if tipo == "customer.subscription.deleted" or objeto.get("status") in ("canceled", "unpaid"):
            usuario.plan = "gratis"
        else:
            items = (objeto.get("items") or {}).get("data") or []
            precio = items[0]["price"]["id"] if items else ""
            usuario.plan = plan_de_precio(config, precio) or usuario.plan
        sesion.commit()
        return usuario.plan
    return None
