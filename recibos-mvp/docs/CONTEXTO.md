# Contexto del emprendimiento

Resumen de todo lo investigado y decidido entre el 26-nov y el 10-dic-2026 en sesiones de Claude Code en la nube, a partir de los newsletters de TLDR del fundador. Es la memoria del proyecto: léelo antes de cambiar el rumbo.

Documentos vivos (editables, privados de la cuenta del fundador):
- Plan de negocio: https://claude.ai/artifact/SyLyJmMHN37zxjsBafrY6Q
- Plan MVP: https://claude.ai/artifact/Qrhr181YSPTHBoF9YLj7Ut

## 1. Cómo se llegó a esta idea

Criterios del fundador (no negociables):
- Producto que se vende solo por internet (web, marketplaces, anuncios). **Sin llamadas ni entrevistas con clientes.**
- Suscripción con cobro automático, mercado masivo, escalable.
- Operable en semiautomático con agentes de IA ("AI-native company").
- **Nada de señales de trading ni estrategias de inversión**, y nada que dependa de su marca personal o de hacerse conocido.

Ideas evaluadas y descartadas:

| Idea | Por qué se descartó |
| --- | --- |
| Consultoría RAG/grafos, auditorías "agent-readiness" | Requieren llamadas y ventas; no escalan |
| Bots de mercados de predicción, backtesting de agentes de trading | Es trading; no quiere señales ni inversión |
| Comunidad de pago / newsletter con marca personal | Depende de su fama |
| Portal SEO con anuncios o afiliación | El CTR del #1 de Google cayó un 44 % en 2026; Statista perdió ~77 % de tráfico de buscadores |
| Plugin "Agent-Ready" para WooCommerce/Tiendanube | Los agentes traen < 1 % del tráfico de tiendas; Cloudflare regala la búsqueda para agentes; los plugins de WordPress pierden ventas porque la gente los pide a la IA |
| Pasarela no custodial de stablecoins para LatAm | Stripe ya da toda la pila (Deel); regulación (MiCA) |
| Impuestos cripto en español (DAC8), plugin Verifactu | Viables pero con más barrera o riesgo; quedan como segunda línea |

**Elegida:** app de recibos por WhatsApp/email para autónomos con paquete trimestral para la gestoría.

## 2. El negocio en cifras (fuentes consultadas el 2-dic-2026)

- 3.501.598 autónomos en España (RETA, oct-2026). ~2 millones de rendimientos en estimación directa (IRPF 2023): presentan 130 y 303 cada trimestre.
- 78,9 % tiene gestoría (ATA, 2024) y paga 60–150 €/mes.
- 92,5 % dice que su carga administrativa ha crecido (ATA, dic-2025).
- Objetivo base a 24 meses: ~1.660 clientes de pago (0,1 % del mercado con gestoría).

### Precios

| Plan | Precio sin IVA | Recibos/mes |
| --- | --- | --- |
| Gratis | 0 € | 10, sin exportación |
| Básico | 7 €/mes o 70 €/año | 60 |
| Pro | 12 €/mes (propuesta: subir a 15 €) | 200 |
| Extra | 0,10 €/recibo | — |

### Unidad económica (peor caso, cliente al límite del plan)

| Coste/mes | Básico 7 € | Pro 12 € |
| --- | --- | --- |
| Stripe (1,5 % + 0,25 € + 0,7 % Billing) | 0,40 € | 0,51 € |
| IA (Opus 5.5, ~$0,02/recibo) | 1,30 € | 4,30 € |
| WhatsApp (0,0166 €/respuesta > 1.000/mes por número desde oct-2026; dato de revendedor, confirmar con Meta) | 1,00 € | 3,32 € |
| Servidor | 0,20 € | 0,30 € |
| Margen | 4,10 € (59 %) | 3,57 € (30 %) |

Palancas: resumen diario por WhatsApp (solo dudosos al momento), Haiku/Sonnet si pasan la medición, Pro a 15 €.

### Proyección 24 meses (mes 1 = feb-2027; sin sueldo del fundador)

| Escenario | Clientes m12 | Ingresos/mes m12 | Clientes m24 | Ingresos/mes m24 | Caja mínima | Rentable cada mes desde |
| --- | --- | --- | --- | --- | --- | --- |
| Conservador | 219 | 1.967 € | 531 | 4.783 € | −3.836 € | mes 13 |
| Base | 542 | 4.882 € | 1.659 | 14.931 € | −3.962 € | mes 7 |
| Optimista | 1.073 | 9.659 € | 4.026 | 36.233 € | −3.616 € | mes 4 |

Supuestos: altas iniciales 15/30/50 al mes creciendo 6/8/10 % mensual (×1,5 en meses de cierre), bajas 7/5/4 %, CAC 30/25/20 €, ARPU 9 €, costes variables 30 %, fijos 120 €/mes, inversión inicial 1.500 €. El supuesto más sensible son las bajas.

## 3. Competencia (precios del 2-dic-2026)

- **Tailride** — rival directo: captura por WhatsApp, Telegram y email; 10 docs gratis; desde 19 $ por 50. Sin foco en normativa española ni paquete para gestoría.
- Billin 8/17/28 €, Contasimple 0/12,95/19,95 €, Quipu 17/30/59 €, Anfix 5,99–99,99 €, TaxDown 29,90/59,90 € (con gestor), Declarando 29,90–99,90 €, Holded 34/69 €, Abaq 39 € (email sí, WhatsApp no).
- Diferenciación: reglas fiscales españolas (NIF del comprador, proformas), producto pensado para la gestoría (canal, no competencia), precio en euros más bajo.

## 4. Normativa que afecta al producto

- IVA deducible solo con factura completa o simplificada con NIF y domicilio del destinatario y cuota desglosada (art. 7.2 RD 1619/2012). Ticket normal → no deducible.
- Plazos 303/130: 1–20 de abril, julio y octubre; 1–30 de enero para el 4T.
- Digitalización certificada: sin software homologado por la AEAT (Orden EHA/962/2007) el cliente debe guardar el papel. El MVP no lo es.
- Conservación: 4 años (prescripción) / 6 años (Código de Comercio).
- RGPD: encargado del tratamiento, subencargados (Anthropic, Meta, Postmark, Stripe, hosting), datos en la UE.
- Verifactu no aplica (no emitimos facturas). NIS2 afecta a email/hosting, en principio no a esta app; confirmar con abogado.

## 5. Plan de producto y lanzamiento

1. Semana 1: 200 tickets reales, medir extracción (> 95 % en campos críticos).
2. Semana 2: WhatsApp Cloud API y email de entrada en real.
3. Semana 3: reglas y cola de dudosos (hecho en código).
4. Semana 4: panel web y exportación.
5. Semana 5: Stripe, prueba de 14 días, textos legales, landing.
6. Semana 6: lanzamiento antes del cierre del 4T (30-ene-2027).

Criterios de decisión el 30-ene y el 20-abr-2027: seguir si acierto > 95 %, prueba→pago > 15 %, > 100 clientes de pago en abril, bajas < 5 %/mes, CAC < 25 €, < 2 h/día de operación.

Canales sin llamadas: gestorías pequeñas (canal principal), anuncios de Meta y Google solo las dos semanas previas a cada cierre, foros/grupos de autónomos, referidos (un mes gratis). No contar con Google orgánico. No bloquear rastreadores de IA en la web.

## 6. Operación con agentes

Extractor, dudosos, soporte (FAQ en Chroma), mantenimiento (Claude Code sobre Sentry, tests y quejas; el fundador aprueba cada despliegue), retención y contenido (borradores; el fundador publica). No se automatiza: desplegar código, publicar en nombre de la marca, mover dinero.

Infra: email de soporte en un buzón real (Workspace, Fastmail o Migadu): el "Enviar como" de Gmail con dominios ajenos desaparece en enero de 2027. No construir sobre acceso OAuth al Gmail del cliente: desde el 1-feb-2027 los agentes solo entran en Gmail vía MCP de Google.

## 7. Riesgos principales

- Tailride baja precios o se especializa en España → moverse rápido con gestorías.
- El cliente se lo monta con IA → apuntar al autónomo no técnico.
- Meta cambia precios/reglas de WhatsApp → resumen diario y email desde el día 1.
- Errores fiscales → reglas en código, cola de dudosos, aviso legal, gestoría revisa.
- Bajas en cuotas bajas → plan anual, recordatorios de cierre.

## 8. Novedades de newsletters posteriores

Ver `docs/NOVEDADES.md` (se actualiza con cada revisión de TLDR).
