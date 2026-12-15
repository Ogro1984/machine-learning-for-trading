# Novedades de newsletters (TLDR)

Hallazgos que cambian algo del plan o del MVP. Lo más reciente arriba. "Leído" = se abrió el artículo; "resumen" = solo el texto del newsletter.

## Revisión del 15-dic-2026 (16 newsletters del 10 al 14 de diciembre)

| Hallazgo | Dato | Qué cambiar |
| --- | --- | --- |
| [QuickBooks en Claude](https://claude.com/resources/articles/intuit-quickbooks-in-claude) (leído) | Más de 85.000 negocios lo usaron solo por descubrimiento orgánico; 80 % repite; 62 % de los nuevos conecta un banco la primera semana. Solo EE. UU. | Los asistentes (Claude, ChatGPT, Gemini en Gmail) son a la vez amenaza y canal. Exponer un **servidor MCP** (subir recibo, consultar trimestre, exportar) y estudiar publicarlo como plugin: distribución sin anuncios |
| [Analyzing quadrillions of tokens on OpenRouter](https://stripe.com/blog/analyzing-quadrillions-of-tokens-processed-on-openrouter-2026) (leído; Stripe/OpenRouter) | Precio medio pagado por millón de tokens −84 % (0,88 → 0,14 $), sobre todo porque la entrada cacheada pasó del 28 % al 85 % | Cachear instrucciones; modelo barato primero y escalar al grande solo si la confianza es baja |
| [Rocket Money: acuerdo de 27,5 M$ con la FTC](https://openclassactions.com/news/rocket-money-ftc-27-5-million-settlement-subscription-cancellation.php) (leído; propuesto, pendiente de juez) | Cobraba 7–14 $/mes; cancelar costaba hasta 15 pantallas; prometía ahorros inflados | Cancelación en 1–2 clics, también por WhatsApp si el alta fue por WhatsApp; precio y renovación en la pantalla de pago; no prometer "€ ahorrados" sin datos. Revisar la normativa de consumo de la UE con el abogado |
| [How agents churn differently](https://saastr.com/how-agents-churn-differently-than-humans-they-pick-before-anyone-shops-leave-without-telling-you-and-rarely-come-back) (leído; anecdótico) | Los usuarios que son agentes se van sin avisar, a veces tras una caída de 48 h | Medir recibos enviados por semana y cliente; avisar a quien lleve 2–3 semanas sin enviar |
| [Gamma creator playbook](https://www.growthunhinged.com/p/gamma-creator-playbook) (leído) | Creadores: 32 % de registros y 25 % de nuevos pagos; YouTube sacó el 41 % de los pagos con una décima parte del gasto | Encuesta obligatoria de "¿cómo nos conociste?" en el alta; probar pocos creadores de YouTube de fiscalidad para autónomos, pagando por publicación |
| [767 startups de YC](https://chrystianschutz.com/blog/yc-767-startups/) (leído; sesgo de selección) | Solo el 8,5 % muestra el precio en su web | Precio visible y autoservicio |
| Transcripción (resumen) | Gemini Transcribe 1 y [Cohere Transcribe 2](https://cohere.com/blog/transcribe-2) (Apache 2.0) | Aceptar notas de voz por WhatsApp ("taxi 23 €") a bajo coste |
| Señal en contra (resumen) | El tráfico de 8 de 10 plataformas de "vibe coding" de consumo cayó entre septiembre y noviembre por churn alto | Confirma el riesgo del SaaS barato de consumo: plan anual y plan para gestorías |

Sin ideas de negocio nuevas que cumplan los criterios en esta tanda.

## Revisión del 10-dic-2026 (28 newsletters del 2 al 9 de diciembre)

| Hallazgo | Dato | Qué cambiar |
| --- | --- | --- |
| [SaaSpocalypse, by the numbers](https://www.growthunhinged.com/p/saas-growth-benchmarks-2026) (leído; datos de ChartMogul, 661 SaaS B2B) | Por debajo de 30 $/mes: GRR 63 %, NRR 74 % (pierden ~1/3 de ingresos al año). A 300–2.999 $/mes, GRR 82 %. Altas nuevas −15 a −25 %; los clientes no se están cambiando a herramientas hechas por ellos mismos con IA | Planificar con ≥ 35 % de churn anual. Empujar el plan anual. Añadir un **plan para gestorías** multicliente (30–300 €/mes). El cuello de botella es la distribución |
| [Teaching financial AI to say "I don't know"](https://www.cesarsotovalero.net/blog/teaching-financial-ai-to-say-i-dont-know.html) (leído; simulación) | Varias señales de validación (segunda lectura ciega, aritmética, contraste) aceptan el 81 % automáticamente con 0,3 % de error; los escaneos fallan ~5× más que los PDF digitales | Segunda lectura solo de total e IVA cuando haya duda; medir fotos y PDF por separado en la evaluación |
| [How much does an AI token cost](https://openrouter.ai/blog/insights/how-much-does-an-ai-token-cost/) (leído) | Precios confirmados: Opus 5.5 4/20 $, Sonnet 5.5 2/10 $ (batch 1/5 $), Haiku 5.5 0,10/0,50 $. El caché abarata ~44 % una llamada repetida | La IA no es el coste crítico; WhatsApp sí. Batch para reprocesos y cierre trimestral |
| [How prices change with user sophistication](https://tomtunguz.com/how-prices-change-with-user-sophistication-in-ai/) (leído) | Inferencia 5–10× más barata al año, pero los flujos con agentes gastan ~1.000× más tokens; margen medio de productos de IA ~45 % | Mantener topes por plan. Nada de "pregúntale a tu contable IA" ilimitado en tarifa plana |
| [On request loses to the agent](https://falkster.com/blog/on-request-loses-to-the-agent) (leído; un solo caso) | Los agentes de SaaStr eligieron proveedor en < 5 min por tener precio público y docs legibles | Precios en HTML claro, comparativa con Tailride en euros y FAQ citables por agentes en la landing |
| [Stripe integration evals](https://stripe.dev/blog/stripe-integration-evals-methodology) (leído; lo publica Stripe) | Con criterio estricto, los agentes de código integran bien Stripe solo el 29,4 % de las veces; lo peor, suscripciones | Tests explícitos de webhooks: impago, reembolso, disputa, cambio de plan |
| [B2B Meta ad playbook](https://www.growthunhinged.com/p/b2b-meta-ad-playbook) (leído; patrocinado por Clay) | ~10 $ por lead en Meta frente a 25 $ en LinkedIn; excluir clientes ahorró un 20 %; Meta necesita ~50 conversiones/7 días | Enviar eventos de conversión (alta y primer ticket) con la API de conversiones, excluir clientes, medir por conversión |
| [Search Console: datos de AI Overviews y AI Mode](https://blog.google/products-and-platforms/products/search/discovery-updates-insights/) (leído) | Desde el 1-dic muestra clics y CTR de las respuestas de IA de Google; hay quejas de datos inconsistentes | Usarlo para medir la landing antes de decidir sobre SEO |
| [QuickBooks en Claude](https://claude.com/resources/articles/intuit-quickbooks-in-claude) (leído) | Categoriza y concilia dentro de Claude; solo EE. UU., sin tickets ni IVA | Señal de que los asistentes absorberán la contabilidad de pymes; vigilar Holded y Quipu |
| Seguridad (resumen) | AWS MadPot: +800 % de intentos de explotación contra sistemas de IA, primer exploit a los 107 min; objetivos: servidores MCP y gateways | No exponer endpoints de administración ni MCP; parchear rápido |
| Herramientas (resumen) | ty 1.0 (tipado de Python con Pydantic); Postgres 19 con `ON CONFLICT DO SELECT`; startupcredits.fyi (créditos sin inversores) | A valorar al pasar a producción |

Sin novedades esta semana en: precios de WhatsApp, Verifactu, factura electrónica, DAC8, AI Act, RGPD, competidores nuevos en captura de tickets.

## Revisión del 2-dic-2026

- El CTR del #1 orgánico de Google cayó un 44 % en 2026 (SE Ranking, 33.553 sitios): Google no es canal principal.
- Bloquear rastreadores de IA resta visibilidad en ChatGPT/Claude: no bloquearlos.
- Los plugins de WordPress han perdido ~la mitad de ventas nuevas porque la gente los pide a la IA.
- El "Enviar como" de Gmail para dominios ajenos termina en enero de 2027: email de soporte en buzón real.
- Airbnb: guardar etiquetas y puntuaciones como línea base fija para evaluar cambios en horas.
