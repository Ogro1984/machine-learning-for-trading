# Novedades de newsletters (TLDR)

Hallazgos que cambian algo del plan o del MVP. Lo más reciente arriba. "Leído" = se abrió el artículo; "resumen" = solo el texto del newsletter.

## Lectura completa del 15-dic-2026 (≈ 880 newsletters del 11-feb al 12-nov, leídos enteros y borrados)

Cada newsletter se leyó entero, semana a semana. **Ninguna idea de negocio nueva cumple los criterios** (todo cae en trading/cripto, enterprise con ventas, infraestructura de grandes o ideas ya descartadas). Lo nuevo que sirve a la app de recibos:

| Tema | Dato | Qué hacer |
| --- | --- | --- |
| Leer recibos ya es gratis | Apple Wallet, Splitwise Itemize, Venmo y Google Wallet leen recibos sin coste; Bank Statement Converter pierde altas por los chatbots | Vender el flujo (IVA, gestoría, WhatsApp, recordatorios, histórico), nunca "foto → datos" |
| Modelos de decisión baratos | [Clef](https://blog.cloudflare.com/clef-decision-models/) (Apache 2.0), OpenAI/Gemini Decisions (~0,10 $/M entrada), Microsoft Decision 1: decisiones tipadas con probabilidad calibrada | Clasificar categoría y "IVA deducible" con confianza; los dudosos a la cola de revisión |
| Extracción con confianza | MotherDuck: 90,2 % de acierto que sube a 97,7 % aceptando solo el 81 % de alta confianza; Mistral OCR 4 y Nutrient dan confianza por campo | Umbral de confianza por campo y revisión solo de lo dudoso |
| Notas de voz por WhatsApp | MAI-Transcribe-2 (~0,10 $/hora), [Voxtral 3](https://mistral.ai/news/voxtral-3/) con API en la UE, Nemotron Transcribe (abierto) | Aceptar "taxi 23 €" por audio |
| Retención | RevenueCat: la baja por poco uso (37 %) supera a la de precio (35 %); en productos que apenas se abren, lo que predice la baja es que dejen de llegar datos | Activación = primer recibo y primer paquete trimestral; alerta si un cliente deja de enviar |
| Pruebas y planes | Pruebas de 7 días convierten un 10 % más que de 3; los planes semanales concentran mucho ingreso en apps | Prueba de 7 días; valorar plan anual y semanal con datos |
| Cobros | Merchants of record pequeños (Whop, Dodo) retienen fondos 180+ días | Stripe directo |
| Seguridad de la cadena de suministro | LiteLLM 1.107.0 en PyPI estuvo comprometido ~2 h el 21-oct-2026 | Fijar versiones con hashes y rotar secretos si hubo exposición |
| Consentimiento | Multa de 1,8 M€ a Elkjop por condicionar el servicio al consentimiento de marketing | El opt-in de recordatorios de WhatsApp debe ser separado y opcional |
| Fraude | La IA ya genera nóminas, extractos y facturas falsas | Detectar duplicados y metadatos raros en recibos subidos |
| Canales futuros | Conectores de Meta Muse (revisión y posible destacado), apps en ChatGPT, plugins de Claude, Stripe Directory | Publicar la app como conector/MCP cuando el MVP funcione |
| Competencia a vigilar | Claude Personal Finance / Claude for Small Business, Xero y Intuit con agentes, Airwallex T:0, Mercury Books, Meta Muse for Small Business | Ninguno cubre IVA español ni gestoría hoy |

## Revisión histórica del 15-dic-2026 (≈ 870 newsletters del 11-feb al 12-nov-2026)

Escaneo de titulares y resúmenes, con lectura completa de ~30 newsletters y ~5 artículos. **Ninguna idea de negocio nueva cumple los criterios.** Lo que afecta a la app de recibos:

| Hallazgo | Dato | Qué cambiar |
| --- | --- | --- |
| [Bank Statement Converter: "business is dying"](https://bankstatementconverter.com/blog/posts/2026-08-28-business-is-dying/) (leído; SaaS de un solo fundador) | Altas nuevas de 191 (enero) a 45 (agosto de 2026); MRR −12 %; las cancelaciones no cambiaron. Sospecha: la gente convierte con chatbots gratis | **No posicionarse como "foto → datos".** El valor es el IVA español, el paquete para la gestoría y el hábito de WhatsApp |
| [La UE ordena a Meta abrir WhatsApp a chatbots de IA](https://www.engadget.com/2191213/eu-orders-meta-to-stop-blocking-rival-ai-chatbots-on-whatsapp) (leído; 10-jun-2026) | Meta prohibió en oct-2025 los chatbots de IA de terceros en la API de WhatsApp Business y en mar-2026 los permitió pagando; la Comisión dictó una medida cautelar para abrirlo gratis; Meta recurre. No queda claro si afectaba a bots de una sola tarea | **Verificar antes de lanzar** la política vigente de WhatsApp Business para un bot que recibe recibos. Email como canal de respaldo |
| [Botkeeper cierra](https://www.cpapracticeadvisor.com/2026/02/09/botkeeper-is-closing-its-doors/) (resumen) | 11 años y ~90 M$ levantados; su IA codificaba > 80 % de transacciones, pero dependía de despachos contables que se consolidaron | Que pague el autónomo; la gestoría recibe gratis. No depender de vender a gestorías |
| [Claude for Small Business](https://www.anthropic.com/news/claude-for-small-business) (leído; may-2026) | Conecta Claude con QuickBooks, PayPal, HubSpot, Google y Microsoft; 15 flujos (cierre de mes, impuestos). Sin recibos ni IVA español | Competidor horizontal a vigilar; la diferencia sigue siendo España y la gestoría |
| Neobancos y redes de pago entran en contabilidad (resumen) | Ramp Accounting Agent, Mastercard "virtual CFO", Airwallex T:0, Mercury Books, Venmo escanea recibos | El OCR es commodity. Vigilar Qonto, Revolut Business, BBVA y Holded. Defensa: normativa, histórico del cliente y canal |
| [Cohere Parse](https://cohere.com/blog/parse) (leído; benchmark propio) | 1,50 $ por 1.000 páginas; autoalojable | El coste de lectura es casi nulo: el margen no depende de él |
| Canales de agentes (resumen) | [Agent Plugins 1.0](https://vercel.com/blog/introducing-agent-plugins), conectores de Muse, Sponsored Agents de ChatGPT, [Stripe Directory](https://docs.stripe.com/directory) | Más adelante: publicar la app como MCP/plugin. Canal, no negocio |
| [Free trials don't make sense anymore](https://www.revenuecat.com/blog/growth/free-trials-dont-make-sense-anymore/) (RevenueCat, resumen) | Recomiendan pruebas cortas o de pago | Valorar el plan gratis de 10 recibos frente a una prueba corta; Flo consigue el 40 % de suscripciones pasados 6 meses con un plan gratis generoso |
| [You might be a consulting company with good tools](https://ben3d.ca/blog/consulting-company-with-good-tools) (resumen) | Si solo usa la app la gestoría, el negocio deriva a servicios | Mantener al autónomo como usuario y pagador |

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
