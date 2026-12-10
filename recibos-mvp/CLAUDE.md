# CLAUDE.md — Recibos MVP

Instrucciones para Claude Code en este repositorio. Lee también `docs/CONTEXTO.md` antes de cualquier decisión de producto o negocio: ahí está todo lo decidido hasta ahora y por qué.

## Qué es

SaaS para autónomos en España: mandan la foto de cada ticket por WhatsApp (o lo reenvían por email), Claude lee los datos, unas reglas fijas en código deciden si el IVA es deducible y cada trimestre se genera un ZIP con un Excel y los tickets renombrados para su gestoría. Se cobra por suscripción con Stripe. La empresa se opera en modo "AI-native": agentes hacen el trabajo diario y el fundador revisa 1–2 h al día.

El fundador escribe en español: responde y documenta en español.

## Comandos

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest                       # 41 tests, sin red ni API
.venv/bin/python scripts/generar_tickets_prueba.py --salida datos/prueba
.venv/bin/python -m recibos.evaluacion borrador --tickets datos/tickets --salida datos/etiquetas.csv
.venv/bin/python -m recibos.evaluacion medir --tickets datos/tickets --etiquetas datos/etiquetas.csv
uvicorn recibos.app:crear_app --factory --reload # API local
docker compose up -d --build                     # app + Postgres
```

## Mapa del código

- `recibos/schema.py`: lo que devuelve la IA (salida estructurada). Ninguna decisión fiscal aquí.
- `recibos/extractor.py`: llamada a Claude (visión, `client.beta.messages.parse`, caché de instrucciones, fallback en Opus/Sonnet).
- `recibos/reglas.py`: reglas fiscales deterministas (IVA deducible solo con factura completa o simplificada con el NIF del autónomo, cuadres, fechas, proformas).
- `recibos/procesar.py`: ticket → gasto → respuesta; límites de plan; duplicados; comandos de texto.
- `recibos/evaluacion.py`: medición de aciertos de la semana 1 con caché por modelo+prompt.
- `recibos/whatsapp.py`, `email_entrada.py`, `pagos.py`, `exportar.py`, `enlaces.py`, `app.py`: canales, Stripe, Excel/ZIP, enlaces firmados, API FastAPI.

## Reglas del proyecto

1. **Las decisiones fiscales van en código, nunca en el prompt.** La IA solo lee el documento. Cualquier regla nueva va a `reglas.py` con su test.
2. **No es asesoramiento fiscal.** Mantén el aviso en la web, las condiciones y cada exportación. Una regla fiscal nueva o dudosa se marca para revisar con un asesor; no la inventes.
3. **Privacidad (RGPD):** datos en la UE, nada de usar tickets para entrenar, no registrar contenido de tickets ni teléfonos en logs.
4. **Coste por recibo controlado:** topes por plan, nada de "IA ilimitada". Si cambias prompt o modelo, mide antes con `recibos.evaluacion` contra la línea base.
5. **Modelo:** `claude-opus-5-5` con esfuerzo `low` por defecto. Cambiar a Sonnet/Haiku solo si la medición lo justifica.
6. **Nunca subas `.env`, claves, tickets reales ni `datos/`** (están en `.gitignore`).
7. Todo cambio con tests: `pytest` en verde antes de commitear.

## Estado (10-dic-2026)

Hecho y probado con dobles (sin servicios reales): extracción, reglas, evaluación, WhatsApp, email, Stripe, exportación, API, Docker.

Pendiente, en este orden:
1. Medir la extracción con tickets reales (meta: > 95 % en fecha, NIF del emisor y total a la vez).
2. Configurar y probar cuentas reales: Meta WhatsApp Cloud API, Postmark Inbound, Stripe (modo test).
3. Resumen diario por WhatsApp (responder al momento solo dudosos) para bajar el coste de mensajes.
4. Panel web mínimo (login por enlace mágico, editar gastos).
5. Cola con Redis, migraciones con Alembic, almacenamiento S3 en la UE.
6. Agente que interprete las respuestas del autónomo a los tickets dudosos.
7. Revisión legal (RGPD, condiciones, reglas de IVA) y lanzamiento antes del 30-ene-2027.
