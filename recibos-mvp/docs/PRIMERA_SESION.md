# Arrancar en tu máquina con Claude Code

## 1. Requisitos

- Git, Python 3.11+ y [uv](https://docs.astral.sh/uv/).
- Docker (opcional, para levantar app + Postgres).
- Claude Code instalado (`npm install -g @anthropic-ai/claude-code` o el instalador oficial).
- Una clave de la API de Anthropic para la extracción (no es la suscripción de Claude: se crea en console.anthropic.com).

## 2. Clonar y comprobar

```bash
git clone https://github.com/<tu-usuario>/recibos-mvp.git
cd recibos-mvp
uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest        # deben pasar los 41 tests
cp .env.example .env              # rellena ANTHROPIC_API_KEY cuando vayas a medir
```

## 3. Abrir Claude Code

```bash
claude
```

Claude Code lee `CLAUDE.md` solo. Para darle el contexto de negocio, empieza con este mensaje:

> Lee `CLAUDE.md`, `docs/CONTEXTO.md` y `docs/NOVEDADES.md`. Resúmeme en 10 líneas el estado del proyecto y qué decisiones están tomadas. Después empecemos con el paso 1 de "Pendiente": medir la extracción. Primero genera los 5 tickets sintéticos y mide con ellos para comprobar el circuito; dime el coste antes de llamar a la API con tickets reales.

## 4. Siguientes sesiones (un objetivo por sesión)

1. **Medición real:** junta tickets en `datos/tickets/`, genera el borrador de etiquetas, corrígelo a mano y mide. Prueba también `--modelo claude-haiku-5-5`.
2. **WhatsApp real:** crea la app en Meta for Developers, un número de prueba y conecta el webhook (usa un túnel como `cloudflared` para tu `localhost`).
3. **Resumen diario de WhatsApp** para bajar el coste de mensajes.
4. **Stripe en modo test:** productos Básico y Pro, webhook, prueba de alta y baja.
5. **Panel web mínimo** y **landing** con lista de espera.
6. **Textos legales** (borradores para revisar con un abogado: privacidad, condiciones, encargado del tratamiento).

## 5. Documentos vivos

- Plan de negocio: https://claude.ai/artifact/SyLyJmMHN37zxjsBafrY6Q
- Plan MVP: https://claude.ai/artifact/Qrhr181YSPTHBoF9YLj7Ut

Se abren con tu cuenta de claude.ai. Puedes exportarlos a Markdown o PDF desde el menú del documento y guardarlos en `docs/`.
