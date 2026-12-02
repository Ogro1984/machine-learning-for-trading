# Recibos MVP

El autónomo manda la foto de un ticket por WhatsApp o lo reenvía por email. Claude lee los datos, unas reglas fijas deciden si el IVA es deducible, y cada trimestre se genera un ZIP con un Excel y los tickets renombrados para la gestoría.

No es asesoramiento fiscal: la gestoría revisa siempre la exportación.

## Qué hay hecho

| Pieza | Archivo | Estado |
| --- | --- | --- |
| Esquema de datos que devuelve la IA | `recibos/schema.py` | Hecho |
| Lectura de tickets con Claude (visión, salida estructurada, caché de instrucciones, fallback ante rechazos) | `recibos/extractor.py` | Hecho, sin probar contra la API real |
| Reglas fiscales fijas (IVA deducible, cuadres, fechas, factura pendiente) | `recibos/reglas.py` | Hecho |
| Medición de aciertos de la semana 1, con caché de respuestas | `recibos/evaluacion.py` | Hecho |
| Flujo ticket → gasto → respuesta, límites de plan, duplicados | `recibos/procesar.py` | Hecho |
| WhatsApp Cloud API (firma, mensajes, descargas, respuestas) | `recibos/whatsapp.py` | Hecho, sin probar contra Meta |
| Email de entrada (formato Postmark Inbound) | `recibos/email_entrada.py` | Hecho, sin probar contra Postmark |
| Exportación trimestral (Excel + ZIP) | `recibos/exportar.py` | Hecho |
| Suscripciones con Stripe (Checkout + webhooks) | `recibos/pagos.py` | Hecho, sin probar contra Stripe |
| API web | `recibos/app.py` | Hecho |
| Tests (41) | `tests/` | Pasan; usan extractor y WhatsApp falsos |

Pendiente: panel web (semana 4), cola con Redis (ahora el trabajo va en segundo plano dentro de FastAPI), migraciones con Alembic, respuestas por email, almacenamiento S3 y un agente que interprete las respuestas a los tickets dudosos (ahora se guardan como nota para la gestoría).

## Arranque local

```bash
uv venv .venv && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest
```

## Semana 1: medir la extracción

1. Junta tickets reales (meta: 200) en `datos/tickets/`. Para probar el circuito antes, genera 5 sintéticos:

   ```bash
   .venv/bin/python scripts/generar_tickets_prueba.py --salida datos/prueba
   ```

2. Pon tu clave en el entorno (`export ANTHROPIC_API_KEY=...`) y crea un borrador de etiquetas con la IA:

   ```bash
   .venv/bin/python -m recibos.evaluacion borrador --tickets datos/tickets --salida datos/etiquetas.csv
   ```

3. Corrige `datos/etiquetas.csv` a mano. Esas etiquetas son tu verdad.

4. Mide:

   ```bash
   .venv/bin/python -m recibos.evaluacion medir --tickets datos/tickets --etiquetas datos/etiquetas.csv
   ```

   El informe queda en `informes/extraccion.md`: acierto por campo, porcentaje de tickets con fecha, NIF y total correctos a la vez (meta: más del 95 %), coste por ticket y la lista de errores.

Las respuestas quedan en caché por modelo, esfuerzo y versión de las instrucciones. Volver a medir no cuesta nada, y para comparar otro modelo basta con `--modelo claude-sonnet-5-5` o `--modelo claude-haiku-5-5`.

Coste orientativo: unos $0,02 por ticket con Opus 5.5, así que 200 tickets cuestan unos $4. El borrador y la medición reutilizan la misma caché.

## Despliegue

```bash
cp .env.example .env   # rellena las claves
docker compose up -d --build
```

Configura en Meta el webhook `https://tu-dominio/webhooks/whatsapp`, en Postmark `https://postmark:CLAVE@tu-dominio/webhooks/email` y en Stripe `https://tu-dominio/webhooks/stripe`.

## Comandos por WhatsApp

- Una foto o un PDF: guarda el gasto y responde con lo leído.
- `NIF 12345678Z`: guarda el NIF para saber qué IVA es deducible.
- `EXPORTAR`: enlace firmado al ZIP del trimestre (planes de pago).
- `PLANES`: enlace a Stripe Checkout con 14 días de prueba.
- Cualquier otro texto, si hay un ticket dudoso, se guarda como respuesta para la gestoría.

## Avisos legales del producto

- Una foto no sustituye al papel: sin software de digitalización homologado por la AEAT, el cliente debe guardar los originales.
- Un ticket sin NIF y domicilio del comprador no permite deducir el IVA (art. 7.2 del RD 1619/2012).
- Datos en la UE, contrato de encargado del tratamiento con cada cliente y lista de subencargados (Anthropic, Meta, Postmark, Stripe, hosting).
