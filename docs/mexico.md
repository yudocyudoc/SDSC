# México · perfil urbano CDMX v1

Corte de consulta del 21 de diciembre de 2026. El control cdmx-01 y su par cdmx-02 cubren del 4 de enero al 4 de julio de 2027. Comparten población, azar, siete mesas de 18 plazas en total, horario y cuatro segmentos de clientes. El segundo deriva el 20 % probabilístico de intenciones a delivery desde el 5 de abril. Los importes están en pesos nominales de referencia, sin proyección de inflación. El perfil se aplica también durante los 140 días de calentamiento.

## Qué se ajustó

| Insumo | Observación | Conversión y alcance |
|---|---|---|
| Clima | [Tacubaya, normales 1991–2020](https://climatebystation.com/en/world/mexico/tacubaya/) | 12 máximas medias, acumulados y días con al menos 1 mm. Probabilidad diaria igual a días húmedos entre días del mes. En días húmedos se añade a 1 mm una gamma con media igual a mm mensuales entre días húmedos menos uno. El modelo concentra las trazas ahí. La forma 1.6, la desviación térmica 1.8 °C y la independencia diaria siguen siendo supuestos. |
| Estancia | [UAEMéx, encuesta en el entorno de Texcoco, gráfico 2.13](https://ri.uaemex.mx/handle/20.500.11799/99210) | Pesos de 9, 12, 33, 26, 15 y 5 % para 10, 15, 30, 60, 120–180 y más de 180 minutos. Se interpola uniformemente en los dos últimos grupos, con tope supuesto de 240. El perfil sustituye las medias japonesas y el multiplicador de trabajo para evitar duplicar estancias largas. Se aplica a visitas, sin inferir diferencias por grupo. La duración efectiva depende además del cierre y la entrega. |
| Carta | [Curiosa, Condesa](https://www.curiosacafe.mx/es/menu/cafe-y-lattes) | Espresso 45, americano 50, capuchino 60, latte 65, avena 80 derivado del suplemento de 15. Precios de entrada. Los otros cinco artículos se conservan. Las promociones relativas usan la carta regional como base. |
| Personal | [Vacante de Pickup Coffee, Hipódromo](https://mx.indeed.com/viewjob?jk=b4baf471018dc87c) | Punto medio de 9,582 a 10,582 mensuales dividido entre 208 horas (48 por semana × 52/12). Se supone un 30 % extra de costo patronal, dando 63.01 por hora para ambos puestos. Es una aproximación de costos basada en una oferta. |
| Plataforma | [Uber Eats México, Lite](https://merchants.ubereats.com/mx/es/pricing/) | 25 % de entrega. El 5 % de inversión comercial se modela por separado sobre venta de app. Se omiten Uber One, impuestos, créditos y promociones adicionales. El empaque de 6 es supuesto. |

La población de 4,000, el perfil horario, el tamaño de los grupos, la paciencia, los turnos, el efecto de lluvia sobre demanda, la renta y otros fijos, el costo variable, el viaje y la tasa de adopción siguen sin medición local. La hora de tomar café en casa o fuera no equivale a la hora de entrada a una cafetería. Las respuestas sobre acompañantes tampoco permiten reconstruir tamaños de grupo por ticket. Se retiran los multiplicadores de estrés de los casos 02 y 03 en ambos brazos mexicanos. Las diferencias frente a esos casos combinan varios cambios y no identifican un efecto geográfico.

## Contrastes reproducibles

Ejecutar los comandos del README. Los archivos siguientes son salidas del evaluador y contienen información privada del mundo sintético.

- [Diagnóstico](diagnostico-cdmx.json). En el control, 26,520 fotos cada cinco minutos dan 67.09 % de mesas y 39.01 % de plazas reservadas. Se pondera por tiempo de apertura. De 17 a 20 sólo se incluyen días abiertos en esa franja. El sensor de plazas representa reservas, no cuerpos sentados.
- La espera media simulada entre llegada y entrega para compras fue 3.03 min para llevar y 2.85 en salón. Como contraste externo, la [encuesta UABC de Tijuana, sección sobre gasto y espera](https://repositorioinstitucional.uabc.mx/server/api/core/bitstreams/41791a69-00d5-4a35-8575-861bbe44a362/content#page=53) reporta 8.59 y 9.18 minutos. Mezcla autoservicio con pedidos para llevar y usa recuerdo de los encuestados. No se ajustó la paciencia para cerrar esa diferencia.
- [Comparación de tres pares](pares-cdmx.json). Durante los 91 días con intervención, los cambios de venta van de +100,557 a +124,366 y los de margen de −22,370.58 a −12,560.94. Sensibilidad sintética a supuestos de sustitución y gastos, sin validez comercial externa.
- [Prueba factorial](carga-cdmx.json). Se varía una dimensión a la vez y después ambas con la misma semilla 20270104. El denominador de abandono son los grupos que entraron a la fila. Quienes se retiran por falta de mesa o deciden no formarse tienen conteos propios.

## Medición pendiente

Para validar localmente, cruzar pagos y entregas con observaciones de llegadas, grupos, reservas y liberaciones por mesa. Contar por separado desistimientos y abandonos, anotando hasta el desenlace a quienes se formaron al final de cada intervalo. Cubrir horas pico y valle, días hábiles y fines de semana. Reservar jornadas completas para contrastar fuera del ajuste. Si faltan eventos de abandono, informar exposición y ampliar la observación en congestión antes de estimar paciencia. Sin ese contraste, este perfil sólo es un escenario regional parcialmente parametrizado.
