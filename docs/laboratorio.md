# SDSC · Dos fases para investigar una cafetería

El objetivo es probar qué se puede inferir y qué vale la pena medir. El ejemplo es sintético. La programación del experimento y los resultados del evaluador deben mantenerse separados del material entregado al investigador.

## 1. Salón y congestión

El caso 02 conserva la población de 4,000 responsables de compra, las condiciones meteorológicas y los horarios del motor. Abre de 7 a 20 y los domingos de 8 a 15. Se eliminan los cambios programados del caso 01. Por eso la comparación 01 contra 02 no estima un efecto causal. El multiplicador de 2.4 actúa sobre los momios de visita y el factor 1.65 sobre la duración de caja. Son supuestos de estrés para obtener eventos observables.

Una visita representa un grupo de una a cuatro personas con probabilidades 59, 28, 9 y 4 %. El responsable conserva el hábito. Cada acompañante solicita una bebida adicional del mismo tipo si hay existencias. El 72 % intenta reservar la mesa libre más pequeña que permita sentarse juntos. Hay cinco mesas de dos y dos de cuatro. Sin mesa adecuada, 45 % acepta llevar. El resto sale. Una reserva fallida por abandono se libera inmediatamente. Tras una compra la salida ocurre al terminar la estancia prevista o recibir el pedido, lo que ocurra después, limitando la estancia al cierre salvo pedidos pendientes. La limpieza bloquea la mesa tres minutos. Las fotos cuentan plazas reservadas por el grupo, aunque alguien esté en caja.

Las medias iniciales de estancia de 36.3 y 65.6 minutos vienen de la tabla 3 del [estudio observacional japonés](https://news-sv.aij.or.jp/chiiki-sympo/38/18.pdf). Se usa una lognormal con desviación logarítmica 0.5. La estancia se duplica al trabajar, supuesto para el 60 % de solitarios estudiantes o freelance que buscan mesa. Las medias finales pueden cambiar con la mezcla, los cierres y la espera. La [tesis de la Ibero](https://www.bib.uia.mx/tesis/pdf/016249/016249.pdf#page=107) motiva distinguir caja de barra en hora pico. No se ajustaron tasas locales con esa tesis. Ni los horarios ni el resto de las probabilidades y costos representan una estimación para México.

El encargado mira el máximo de grupos en fila de caja en las primeras tres horas, con fotos cada cinco minutos, sin ruido. Si alcanza cuatro, agrega una persona a caja las primeras tres horas del día siguiente. Es una política específica, no un optimizador. La demanda futura responde a espera, hábito y calidad del motor original.

## 2. Delivery

El caso 03 deriva al canal remoto el 20 % probabilístico de las intenciones de visita desde el 5 de abril. No añade una población nueva. Se evita la caja física y se comparte inventario, estaciones, baristas y cola de producción. La duración de viaje varía uniformemente de 10.5 a 31.5 minutos. La espera de preparación alimenta la memoria y el tiempo total afecta al hábito con 21 minutos de tolerancia adicional. No hay flota, rutas, radio geográfico ni cancelaciones en tránsito.

Margen diario simulado = venta efectiva menos 34 % variable, 1,600 fijos, 70 por hora de turno, 25 % de venta remota y 6 por envío. Todo en MXN supuestos. El costo variable es una aproximación agregada. No suma de nuevo el inventario. Los registros de caja pueden omitir tickets, así que las ventas del evaluador pueden diferir del POS.

## Datos y medición

Se conservan las ocho tablas iniciales. Las cinco adicionales son opcionales.

| Tabla | Unidad y disponibilidad |
|---|---|
| salon | Foto de mesas, plazas y limpieza cada cinco minutos |
| canales | Grupo y canal por ticket visible |
| conteo | Grupos perdidos por motivo en intervalos de 15 minutos según llegada |
| envios | Solicitud, fin de preparación y recepción de pedidos remotos |
| costos | Nómina, fijos, variables, costos de app y refuerzo por día |

El sensor antiguo cuenta personas al entrar y grupos en fila, con ruido. Los remotos quedan fuera. Conteo y salón representan mediciones ideales solicitables, sin error adicional. El conteo supone seguimiento de cohortes de llegada hasta su desenlace. No entregar estas mediciones de inicio en el brazo progresivo.

## Ensayos de investigación

1. La inferencia usa solo salón, canales y POS. Se inicia cada día con cero mesas. En cada intervalo de cinco minutos se retiene exp(−5/τ) del stock previo y se agregan tickets de salón distintos. Si se rebasa el aforo, se reducen ambos stocks proporcionalmente. Este modelo aproximado usa pagos como sustituto de entradas. Omite las reservas anteriores al pago, la limpieza y los tickets perdidos. Se comparan ocho combinaciones de permanencia efectiva, unas comunes y otras por tamaño. No se estima la duración individual real.
2. Se ajusta hasta el 4 de abril y se contrasta a partir del día 5. El umbral exploratorio de 1.5 mesas de error absoluto medio en ambos tramos admite seis de ocho combinaciones en 02 y 03. Con 01 falta medición y se suspende. La siguiente observación es cronometrar reserva, llegada y salida por grupo en horas pico y valle. Este ejercicio es retrospectivo. No se afirma que exista validación externa.
3. El laboratorio compara seis reglas de adquisición en una pregunta más pequeña. Investiga si hubo pérdidas por mesa y por fila. Usa un catálogo fijo de cuatro posibilidades. Una pérdida observada excluye los mundos que la prohíben. Los ceros por sí solos no descartan nada. Las políticas completa y progresiva recorren el catálogo en orden, barata ordena por tarifa, discriminante solicita conteo, decisión contextualiza con costos antes del conteo y parada aplica además un límite de dos rondas sin avance. Son heurísticas con costos y demoras simulados, no cálculos de valor esperado. No hay protección de acceso en la API. El presupuesto solo rige el ensayo local.
4. Con presupuesto 40, en 01 se suspende la pregunta de pérdidas. En 02 y 03 se observan ambas pérdidas. La consulta directa cuesta 8 unidades frente a 24 con acceso completo porque la regla ya conoce la medición decisiva. No demuestra superioridad general. Con presupuesto 7 la consulta directa se suspende. La bitácora registra solicitudes, costo, demora y alternativas. Este piloto no ejecuta automáticamente el flujo completo de Buffalo-Lab ni descubre mecanismos fuera del catálogo.

## Prueba del evaluador

El módulo comparar usa la verdad solo para puntuar después, verifica igualdad del historial diario anterior y compara los 91 días finales con y sin canal remoto. Resultados de tres pares con los supuestos anteriores.

| Semilla | Envíos | Cambio en ventas | Cambio en margen |
|---|---:|---:|---:|
| 20270104 | 4,158 | +207,927 | +2,710.40 |
| 20270105 | 4,072 | +217,774 | +13,597.09 |
| 20270106 | 4,149 | +209,698 | +3,919.51 |

Estas cifras sustituyen las del commit 8c65b88. Al excluir los rechazos sin mesa del aprendizaje de espera y del boca a boca, el efecto sobre el margen cambia de signo en las tres semillas de estrés. En los pares CDMX sigue siendo negativo.

El resultado depende de la comisión, el empaque, la sustitución de visitas y la congestión. No es una recomendación comercial. Para variar supuestos se puede copiar la configuración con otro identificador. El comparador admite otras semillas y proporciones.
