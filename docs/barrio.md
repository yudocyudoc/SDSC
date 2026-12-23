# Qué se puede averiguar de una cafetería pequeña

El perfil [barrio-01](../casos/barrio-01.json) permite investigar dos problemas distintos. ¿Por qué bajaron los tickets? ¿Qué medición ayudaría a distinguir explicaciones sin observar todo el negocio? Es un escenario sintético, sin validación contra un establecimiento completo. Ninguna cifra simulada estima el promedio mexicano.

## Resultados de desarrollo

Cinco condiciones de 182 días por tres semillas. Del 4 de enero al 4 de abril de 2027 hay 91 días de referencia tras el calentamiento. El 5 de abril comienza el cambio y continúa durante los 91 días restantes y los avances. Para cada semilla, los cinco historiales anteriores coinciden. [Resultados por réplica y periodo](barrio.json).

Promedios diarios de tres semillas. El tránsito real sólo lo ve el evaluador. Los tickets son folios distintos registrados y la venta registrada se calcula en MXN con cantidad por precio en caja.

| Condición | Pasos después | Tickets antes | Tickets después | Venta antes | Venta después |
|---|---:|---:|---:|---:|---:|
| Sin cambio | 1,840 | 102.03 | 102.10 | 10,984 | 10,954 |
| App al 20 % | 1,804 | 102.03 | 108.07 | 10,984 | 11,628 |
| Paso de .32 a .24 | 1,383 | 102.03 | 77.19 | 10,984 | 8,375 |
| Captación de 3 a 2.25 | 1,840 | 102.03 | 80.85 | 10,984 | 8,712 |
| Doble duración de caja | 1,840 | 102.03 | 90.41 | 10,984 | 9,739 |

El POS permite detectar el cambio en un solo caso. Un aforo nuevo no recupera el anterior. En ausencia de una referencia independiente, Buffalo debe mantener abiertas las explicaciones compatibles. El contraste antes/después tampoco aísla por sí solo el efecto del cambio frente a estacionalidad u otras causas.

Para iniciar una sesión de desarrollo en el proceso del custodio se usa el constructor del escenario. El JSON barrio-01 sin modificaciones sigue siendo el control. Cada escenario necesita un archivo de sesión distinto.

```python
from sdsc.contraste_barrio import escenario
from sdsc.prueba import Sesion
sesion = Sesion(escenario("menos_paso"), "desarrollo-paso.sqlite")
```

Opciones disponibles para el custodio en este ejemplo público: base, app, menos_paso, menor_captacion y caja_lenta. No se transmite el nombre del escenario por HTTP.

### Prueba del horario de medición

En la primera réplica compró el 90.44 % de los grupos presenciales. Se reprodujeron 16 diseños sobre el mismo historial. Cada uno observa el 65 % esperado de grupos en su ventana y sigue su desenlace incluso si ocurre después. [Resultados completos](muestreo.json).

| Horario | Días desde apertura del estudio | Grupos observados | Compraron | Diferencia en puntos |
|---|---:|---:|---:|---:|
| 8 a 10 | 182 | 4,141 | 81.77 % | −8.67 |
| 12 a 14 | 182 | 1,475 | 96.75 % | +6.31 |
| 17 a 19 | 182 | 2,399 | 88.91 % | −1.53 |
| Toda la jornada | 7 | 490 | 91.22 % | +0.78 |
| Toda la jornada | 182 | 13,371 | 90.31 % | −0.13 |

La cercanía de una semana al objetivo no establece una duración suficiente. Los domingos se cierra a las 15 h. La muestra vespertina excluye esos días. Para una medición real, alternar bloques entre apertura, valle y cierre, incluir fines de semana y ponderar por grupos que llegan a cada estrato. Contar por separado minutos de observador y grupos registrados. El costo en puntos de la API es experimental.

## Qué existe y qué se registra

| Concepto | Definición operativa | Evidencia |
|---|---|---|
| Paso | Cruce de una persona frente al local, incluidos quienes entran. No identifica personas únicas. | Banqueta por cuarto de hora, omisión individual supuesta del 5 %. |
| Visita física | Entrada de un grupo de una a cuatro personas, compre o no. | Sensor por cinco minutos cuenta personas. Omite grupos con probabilidad .04 y duplica con .015. |
| Grupo | Una decisión de servicio por responsable y acompañantes. Los acompañantes pueden consumir productos distintos. | Muestra manual, perturbación de tamaño de ±1 con probabilidad .05 y mínimo uno. |
| Pedido y compra | Solicitud atendida con al menos un artículo disponible, cobrada en un pago. Puede haber surtido parcial. | Terminal de tarjeta independiente del POS. No cubre efectivo ni app. |
| Ticket | Un folio real por compra. El POS puede perderlo o confundir artículos. | Contar folios distintos, no filas. En la API el mismo folio opaco enlaza terminal y caja. |
| Preparación | Las bebidas y alimentos compiten por tiempo de barra. Sólo el café requiere estación. | Comandas por bebida, con demoras de cierre. |
| Espera | Llegada a entrega de la última pieza, en compras presenciales. | Muestra en minutos con ruido de 15 segundos de desviación. |
| Reserva | Una mesa se asigna al llegar, sin compartir. Se libera al salir y después se limpia. | Salón cada cinco minutos, plazas reservadas. |
| Pérdida | Sin mesa, no se formó, abandono después de formarse antes de atención, o sin producto. | El evaluador conoce el motivo. La muestra de campo sólo registra si hubo pago. |
| Conocimiento del encargado | Respuestas configurables de procedimiento, estimación o desconocimiento. | Entrevista. La categoría describe la declaración y no certifica su exactitud. |

El motor mantiene una población de 4,000 posibles responsables. El paso se sortea entre personas disponibles en horario, con su grupo. La entrada condicional usa la propensión de visita anterior multiplicada por captación y acotada a uno. Los cambios de tipo `calle` permiten variar `paso` y `captacion` por fecha. El pedido remoto sustituye una intención y sale del conteo físico. La regla no incluye repartidores en puerta, múltiples cruces, pagos separados ni grupos que comparten mesa. El horario exterior hereda el de potenciales compradores. Se requiere aforo independiente para modelar tránsito ajeno a esa población.

### Acceso

Desde la raíz con las dependencias de requirements.txt instaladas, ejecutar

```sh
python -m sdsc.generar casos/barrio-01.json
python -m sdsc.contraste_barrio
python -m sdsc.muestreo
python -m unittest discover -s tests
```

El primer comando escribe CSV en datos/barrio-01 y estados privados de desarrollo en verdad/barrio-01. El segundo y tercero imprimen JSON. En [la fachada restringida](prueba.md), GET /estado incluye unidades y tarifas. POST /medir/entrevista cuesta cero, banqueta y terminal dos puntos cada una y muestra tres. GET /datos/ seguido del nombre entrega lo adquirido. Banqueta y muestra requieren un plan de días y horas para el futuro. Consultar [la agenda](prueba.md#trabajo-de-campo). El experimento local de horarios usa el historial completo sólo para evaluación. El investigador no debe acceder al árbol de archivos, la API general ni los resultados de evaluación en una prueba ciega. Estos ejemplos son públicos.

## Economía física

Siete cafés (espresso, americano, capuchino, latte, latte de avena, cortado y latte frío), pan dulce, cuernito de jamón, chapata y gelatina de yogur. Alimentos comprados listos por pieza. Se reservan 45 segundos de trabajo por alimento antes de aplicar variación y preparación por lote. El vaso desechable se descuenta sólo fuera del salón. El inventario se balancea por insumo y día. Saldo final = inicial + recepción − consumo − merma.

El margen usa ventas reales menos consumo valorizado, merma valorizada, terminal, nómina, gastos de app y fijos. El perfil reemplaza al cierre el cálculo heredado de porcentaje variable y fijo diario. La tarifa de tarjeta se aplica a pagos presenciales con tarjeta. La app incluye comisión, promoción y empaque. La renta, servicios, administración, mantenimiento, depreciación y trabajo del dueño suman 67,300 MXN por 30 días antes del redondeo. El margen excluye impuestos y financiamiento. No representa flujo de caja ni utilidad neta.

En la base se consumen 85.76 kg de café y se pierden 7.37 kg al mes. Subir 100 pesos el kg reduce el margen unos 9,313 pesos si los volúmenes no cambian. La merma total de 19,064 pesos al mes requiere verificación. Se descarta todo el fresco restante cada noche, incluso gelatinas, y se aplica una pérdida estocástica a existencias de café y leche. Faltan caducidades por lote y separación de purga, calibración, desperdicio y deterioro.

## Evidencia y transferibilidad

La revisión priorizó precios y estudios mexicanos. Cuando cambian país, definición o tipo de local se conservan como contraste. El [catálogo INEGI](https://www.inegi.org.mx/contenidos/app/scpm/scpm_completo.pdf#page=909) agrupa cafeterías con otros formatos. No inferimos una cafetería de 18 plazas dividiendo agregados del sector.

| Evidencia | Uso y límites |
|---|---|
| [Curiosa, Condesa](https://www.curiosacafe.mx/es/menu/cafe-y-lattes) | Espresso 45, americano 50, capuchino 60, latte 65 y cortado 55 MXN. Suplemento de avena según perfil anterior. Latte frío y alimentos son escenarios. |
| [Cielo Abierto Café](https://cieloabiertocafe.com/mayoreo) | 376 MXN/kg de grano entero en bolsas de 1 kg, escala 15 a 249 kg sin envío. Es una cotización de referencia. |
| [Profeco, septiembre 2025](https://revistadelconsumidor.profeco.gob.mx/media/revistas/sumario/sumario_estudio_de_calidad_2025_9_JbCeOUJQ.pdf#page=3) | 28 MXN/litro de entera ultrapasteurizada Al-Día. Precio minorista de referencia, sin contrato mayorista. |
| [Banxico, restaurantes, débito](https://www.banxico.org.mx/servicios/tasas-de-descuento-para-tarjetas-de-debito-por-gir/%7BD55B5289-0474-B33F-EA53-212B9EDAAE2D%7D.pdf) | 1.5 % como escenario próximo al 1.49 % de un proveedor. Falta mezcla crédito/débito y contrato local. |
| [Uber Eats México](https://merchants.ubereats.com/mx/es/pricing/) | Lite 25 % más inversión comercial del 5 %. Adopción, empaque y viaje son supuestos. |
| [Specialty Coffee Association](https://sca.coffee/sca-news/25-magazine/issue-3/defining-ever-changing-espresso-25-magazine-issue-3-zyx36) | Encuesta de baristas, 18–20 g. Receta base de 18 g más variación física. |
| [Estudio de duración, tabla 1](https://eurekamag.com/research/002/958/002958818.pdf#page=3) | Tiempos de 30.2 y 38.9 min para personas solas y 42.8 y 51.2 para grupos según lectura. Medias ponderadas redondeadas de 37 y 44 min. Muestra observacional con sesiones incompletas. Se conserva el multiplicador de trabajo, por lo que la media efectiva puede ser mayor. |
| [UAEMéx, gráfico 2.13](https://ri.uaemex.mx/handle/20.500.11799/99210) | Encuesta local histórica con 33 % en 30 min, 26 % en una hora y 20 % desde dos horas. El perfil anterior usa la distribución declarada. Barrio explora otra hipótesis por tamaño de grupo. |
| [UABC, Tijuana](https://repositorioinstitucional.uabc.mx/server/api/core/bitstreams/41791a69-00d5-4a35-8575-861bbe44a362/content#page=53) | Gasto declarado 122 por cliente y esperas de 8.59 y 9.18 minutos. Incluye autoservicio. Un ticket grupal no equivale al gasto individual. |
| [Ladies First?](https://sandcat.middlebury.edu/econ/repec/mdl/ancoec/0711.pdf) y [LineKing](https://cse.buffalo.edu/~demirbas/publications/lineking.pdf) | El primer estudio encuentra 99.3 segundos desde pedido, el segundo describe una semana con tiempos usualmente entre 2 y 20 minutos. En Barrio hay 9.86 s de fila, 69.42 de caja y 123.02 de preparación en promedio. Los relojes y formatos difieren. |
| [Perfil CDMX anterior](mexico.md) | Se heredan clima de Tacubaya y costo laboral de 63.01 MXN/h de una vacante con recargo supuesto. No se actualizan por inflación. |

## Qué medir antes de usarlo en un negocio

1. Cruzar conteos simultáneos de peatones, personas en puerta, grupos y pagos por franja. Registrar reingresos y repartidores aparte. Priorizarlo si se investiga demanda.
2. Cronometrar llegada, inicio de caja, cobro y entrega por pedido. Seguir hasta el desenlace incluso cuando termina la ventana. El abandono base es casi nulo y aún no está validado.
3. Conciliar folios de terminal, POS y comandas distinguiendo efectivo y canales. Contar pagos divididos antes de aceptar un folio por grupo.
4. Contrastar kg recibidos, inventario inicial y final, dosis, producción y desecho por lote. Sustituir costos de alimentos, renta, recibos y pagos al dueño por comprobantes.
5. Reservar días completos y comparar por horario, tamaño de grupo y canal fuera del ajuste. Las tres semillas prueban sensibilidad interna. No cuantifican variación entre cafeterías reales.
