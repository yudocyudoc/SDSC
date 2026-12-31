# SDSC: auditoría de conducta de clientela, fase 1

Referencia congelada: GitHub `49ad843eb1aaacb8ca28b7ef7ac3e12532cb8a48`.
No se modificaron las configuraciones históricas ni el contrato de observación.
No se usaron residuos de M-03/M-04 para fijar parámetros.

## Evidencia y límites de transferencia

- De Vries, Roy y De Koster (2018), [Worth the wait?](https://doi.org/10.1016/j.jom.2018.05.001).
  Analizan registros de 94,404 clientes de un restaurante indio durante doce meses:
  relacionan espera con abandono, intervalo hasta volver y duración de estancia.
  Respalda mantener separados los efectos de la visita presente y de visitas futuras.
  No calibra los coeficientes de SDSC ni un café de servicio rápido en CDMX.
- Lu, Musalem, Olivares y Schilkrut (2013),
  [Measuring the Effect of Queues on Customer Purchases](https://repositorio.uchile.cl/handle/2250/126320).
  [Texto](https://repositorio.uchile.cl/bitstream/handle/2250/126320/Measuring%20the%20Effect.pdf?sequence=1).
  Usan imágenes de colas y ventas de un supermercado. Encuentran efectos no lineales,
  heterogeneidad y reacción a longitud visible de fila que no se corrige totalmente
  por velocidad de servicio. Respalda contrastar percepción de longitud contra
  estimación temporal; no transferir un número de minutos del mostrador al café.
- [LineKing: seguimiento de espera en cafetería](https://www.cse.buffalo.edu/~demirbas/publications/coffee.pdf):
  observación directa de una cafetería universitaria durante una semana (tiempos observados normalmente entre 2 y 20 min) y medición de tiempos
  de espera incluyendo servicio, no de tolerancia al abandono. No convertir
  espera observada en paciencia ni inferir de ella el intervalo hasta regresar.

Se consultaron los resúmenes y extractos de estos estudios; no se ajustó un modelo
a sus microdatos. Ningún número nuevo se presenta como estimación empírica local.

## Inventario implementado (20 parámetros)

El módulo `sdsc/clientela.py` es el catálogo ejecutable: nombre, valor histórico,
límites técnicos, perfiles de contraste. Los límites son restricciones de
simulación, no intervalos de confianza ni distribuciones de parámetros.

| Mecanismo | Valor histórico | Unidad / significado | Estado |
| --- | --- | --- | --- |
| Paciencia | 7.5, sigma 0.4 | mediana minutos, dispersión logarítmica antes de multiplicadores | supuesto |
| Tipo | 0.85 / 1.15 | oficina / demás, además multiplicadores urbanos | supuesto |
| Variación de visita | sigma 0.25 | lognormal por persona-día | supuesto |
| Puerta | 0.8 | multiplicador de paciencia para desistir antes de formarse | supuesto |
| Abandono | 1.0 | multiplicador de paciencia hasta inicio del cobro | supuesto |
| Señal de puerta | 55 / 45 | segundos por grupo en caja / artículo pendiente | supuesto |
| Ajuste por cajeros | 1.0 | exponente de división por número de cajeros activos | supuesto |
| Memoria inicial | 3.5 | minutos recordados antes del calentamiento y para nuevos vecinos | supuesto |
| Actualización memoria | 0.3 | fracción de diferencia por visita, excluye sin mesa | supuesto |
| Peso espera | 1.1 | coeficiente de espera recordada / paciencia en logit | supuesto |
| Peso hábito | 3.4 | coeficiente del hábito en logit | supuesto |
| Peso calidad | 2.0 | coeficiente de calidad en logit | supuesto |
| Olvido hábito | 0.012 | fracción diaria, multiplicada por persistencia urbana | supuesto |
| Aprende hábito | 0.13 | fracción del hábito faltante por buena visita, ajustada por calidad | supuesto |
| Retiene hábito | 0.72 | fracción restante tras visita mala | supuesto |
| Actualiza calidad | 0.25 | fracción de diferencia tras compra | supuesto |
| Boca a boca | 1.0 | multiplicador relativo del coeficiente histórico de cada caso | supuesto |

Los mecanismos estructurales tienen respaldo cualitativo parcial; sus números
siguen sin calibración. En particular, la paciencia subyacente no se deduce
de la espera de los que lograron comprar (muestra seleccionada), y un límite
de puerta no equivale a una cancelación después de pagar.

## Mundos rivales

| Perfil | Cambio |
| --- | --- |
| historico | sin cambios |
| sin_retorno_operativo | peso de espera, hábito y calidad igual a cero, conserva operación y demanda exógena |
| retorno_debil / retorno_fuerte | cambia intensidad de respuesta a experiencia |
| paciencia_corta / paciencia_larga | mediana base 4 / 12 min |
| puerta_visible | longitud de caja sin dividir por cajeros, no observa barra |
| puerta_informada | señal de caja y mayor influencia de artículos pendientes |
| memoria_lenta / memoria_rapida | modifica aprendizaje y olvido |

Los números 4, 12, etc. son contrastes de sensibilidad, **no** percentiles
observados ni frecuencias de negocios reales. No hay una mezcla de probabilidades
sobre estos perfiles. Pueden cruzarse e introducir nuevas alternativas. La
variante sin retorno también cambia el nivel de demanda basal; no comparar
ingresos absolutos entre variantes como si la captación inicial fuese idéntica.
Para aislar una intervención se requiere un par con/sin intervención **dentro
de cada perfil**, con historial común. La dispersión de paciencia individual
y de visita continúa activa; no se sustituye por un umbral común.

## Uso del evaluador (privado, no del investigador)

```bash
python -m sdsc.generar_clientela --semilla 1234 --salida /tmp/mundos-clientela
python -m sdsc.generar /tmp/mundos-clientela/clientela-roma-paciencia-larga.json
```

Se generan 50 configuraciones (5 barrios por 10 perfiles) con semilla de
identidad y capas compartidas por barrio y manifiesto SHA-256. El número anterior
es solo un ejemplo; para examen ciego, elegir después de congelar al investigador,
guardar las configuraciones y los resultados verdaderos fuera de su acceso.
No publicar el manifiesto ni la verdad junto a los registros observables.
La API y las tablas actuales se conservan; no se agregan parámetros ocultos a las
respuestas del negocio. Se pueden aplicar políticas por las vías existentes.

## Inventario pendiente de calibración, por subsistema

No se modifican estos números hasta tener evidencia pertinente. Los valores
son ejemplos de los literales/configuraciones a revisar, no una auditoría
exhaustiva de cada constante del repositorio.

| Subsistema | Lugar | Qué contrastar | Evidencia necesaria |
| --- | --- | --- | --- |
| Llegadas | mundo.py, variacion.py, urbano.py | logit base -4.35, dispersión 1; oscilación intradía, llegadas por ráfagas, clima | tickets + conteo de puerta, peatones, día y horario |
| Grupos / salón | local.py, operacion.py | proporciones .59/.28/.09/.04, sigma estancia .5; reserva al entrar; limpieza; alternativa llevar | llegadas grupales, estancia censurada, ocupación sucia y limpia |
| Caja / barra | mundo.py, barrio.py, aprendizaje.py | base cobro 52 s, ruido lognormal .28, estación 45 s; recetas, ritmo/experiencia | cronometraje por persona, producto, cola y carga |
| Disponibilidad | mundo.py, variacion.py, operacion.py | ausencia 2.5%, tardanza, cobertura, descansos, tareas administrativas, fallas | horarios vs asistencia efectiva, tiempo dedicado y averías |
| Instrumentos | barrio.py, registros.py, pagos.py | error de conteo Poisson .02 por foto, omisiones, muestra, ruido de espera .25 min, POS/cierres | conteos duplicados, conciliación y cronometraje independiente |
| Finanza e insumos | mundo.py, barrio.py, pagos.py | precios, márgenes, comisiones, recetas, mermas, pedidos | facturas, ventas, inventarios y normas aplicables |
| Entorno | urbano.py, contexto/, mexico.py | clima real de reanálisis pero elasticidades supuestas; vacaciones, competencia | demanda y clima local, calendario, geografía, series comparables |
| Retención | clientela.py | respuesta por visita y cohorte, longevidad, sustitución de negocios | visitas identificadas (con consentimiento) y tiempos hasta retorno, con censura |

La validación debe usar patrones independientes: distribución y cola superior de
tiempos, proporción que desiste vs abandona, compras, retornos por cohorte,
y respuesta en un cambio de condiciones. Si una política parece buena solo
en los mundos con una retroalimentación concreta, debe explicitarse.

## Comprobación de la implementación

- Suite completa: 84 pruebas aprobadas.
- Comparación de registros y verdad serializados, SHA-256 idéntica antes/después
  durante siete días (incluido el efecto del calentamiento): caso-01, vivo-reforma,
  vivo-roma. Esto no demuestra igualdad de todos los posibles casos.
- Se generaron las 50 configuraciones de ejemplo sin publicar sus semillas/verdad.

Diagnóstico público, no ciego: `python -m herramientas.diagnostico_clientela`.
Roma histórico, sin otros cambios, 4 semanas iniciales, caja triplemente lenta
29 enero–11 febrero 2024, seguida de dos semanas con velocidad normal.
Cada fila compara con el mismo perfil sin ralentizar; todas las visitas del
periodo anterior fueron idénticas dentro del par.

| Perfil | Visitas durante la racha (sin/con) | Visitas después (sin/con) | Compras después (sin/con) |
| --- | ---: | ---: | ---: |
| Histórico | 2582 / 2292 | 2523 / 2085 | 2093 / 1796 |
| Sin retorno | 1792 / 1792 | 1713 / 1713 | 1491 / 1487 |
| Retorno débil | 2327 / 2216 | 2170 / 1997 | 1825 / 1709 |
| Retorno fuerte | 1772 / 1538 | 1650 / 1354 | 1458 / 1237 |

No es un examen de realismo externo, ni una calibración del arrastre.
La demanda basal cambia entre perfiles: el efecto de memoria se evalúa
respecto del control propio, no comparando los ingresos brutos entre filas.
