# SDSC: servicio y capacidad productiva — fase 3

Fase posterior a clientela y llegadas (9cfeb34). El mundo histórico no se
recalibra ni se sustituye. El generador sigue siendo la realidad sintética;
no se ha modificado Buffalo ni OpenModelica.

## Evidencia disponible

**CDMX.** Buzali, Elizondo, Muñiz y Sánchez (2024), Universidad Iberoamericana,
[Simulation-Optimization of a Coffee Shop in Business District: A case study of Starbucks in Mexico City](https://ieomsociety.org/proceedings/2024bogota/42.pdf),
[DOI 10.46254/SA05.20240042](https://doi.org/10.46254/SA05.20240042), sección
4.1, pp. 196–197. Observaciones de una sucursal de Samara Shops, Santa Fe.
El artículo informa 30 observaciones de tiempos de caja y preparación.
Las distribuciones publicadas, interpretadas en minutos en el modelo y
convertidas a segundos, son:

| Etapa | Ley | Mínimo s | Moda s | Máximo s | Media teórica s |
| --- | --- | ---: | ---: | ---: | ---: |
| Caja por atención | Triangular | 22.68 | 61.80 | 190.86 | 91.78 |
| Preparar pedido de bebida | Triangular | 61.20 | 129.60 | 129.60 | 106.80 |
| Preparar pedido de comida | Uniforme | 24.00 | — | 160.98 | 92.49 |
| Preparar pedido mixto | Triangular | 63.00 | 63.00 | 231.06 | 119.02 |

La fuente no aporta los microdatos ni intervalos de ajuste. No sabemos si la
ley se transfiere a otras sucursales, canales o franjas. No es una calibración
de las cinco cafeterías de SDSC. En particular, las tres distribuciones de
preparación son **por pedido de una categoría**, no tiempos de manos por
artículo ni tasas de ocupación de estación. No se incorporan como tales.

**Concurrencia.** Kwak, Mijatovic, Sun, Ulrich y Waltenburg,
[Developing Starbucks Mobile Order & Pay Algorithm Using Queueing Theory](https://ise.washington.edu/files/students/seniorprojects/senior_starbucks.pdf),
Universidad de Washington, póster de proyecto estudiantil. Informa 1,156
observaciones, 18 días y 10 establecimientos/instalaciones (incluye cinco
observaciones en entornos de ensayo). En productos consecutivos con
solapamiento, el promedio de tiempo solapado fue 55 s. Distingue productos,
personal en producción y personal de otras tareas. Esto respalda examinar
el mecanismo de secuenciación, no el coeficiente histórico 0.55 de SDSC.
El tiempo de solapamiento no equivale por sí solo a ahorro de mano de obra.

## Auditoría de lo que ya existe

| Mecanismo | Valor o estructura previa | Fase 3 |
| --- | --- | --- |
| Caja | 52 s × demora local × ritmo × lognormal sigma .28 | Ley triangular Santa Fe opcional; mediana histórica configurable |
| Barra | tiempos de receta por artículo (38–90 s en barrio), ruido .28 | Se mantienen; dispersión y multiplicadores por tarea configurables |
| Complejidad caja | una duración por grupo, independientemente del número de artículos o pago | Sigue pendiente; no hay medición por componente |
| Secuenciar | dos artículos consecutivos iguales, segundo cuesta 55 % | Opción de desactivar o cambiar factor; no es simultaneidad arbitraria de bebidas distintas |
| Máquina | hasta 45 s de ocupación por estación, limitado a duración del trabajo | Configurable; no separa todavía extracciones autónomas y manos |
| Experiencia | ritmo por turno, suplente 1.15, novato por práctica, aprendizaje opcional | Factores adicionales por persona y tarea, sin atribuir habilidad a edad o contrato |
| Ausencia, fatiga, prisa | variación de ritmo, bajas, ausencias y pausas ya implementadas | Conservadas; frecuencias y relaciones no calibradas |
| Tareas secundarias | deuda, ventanas, bloques, prioridad de ocio o protegida | Contraste de política ya existente, sin cambiar horas de trabajo requeridas |
| Calidad | bebidas rehechas y experiencia cliente; aprendizaje no conectado a calidad | Sin calibración ni inferencia de calidad a partir de velocidad |
| Cierre/turnos | suplencia y permanencia del último trabajador si hay trabajo pendiente | Conservado; no confundir horas de turno con atención efectiva |
| Registros | POS y cierre administrativo de comandas pueden diferir de operación | Traza física privada, no una fuente observable para el investigador |

La triangular se obtiene transformando el mismo rango aleatorio que el
lognormal histórico, sin sortear de nuevo. Los valores de Santa Fe son la
ley de referencia **antes** de los multiplicadores locales ya existentes
(p. ej., demora de caja 1.25 en los cinco vivo), ritmo, prisa, aprendizaje
y orientación. Por tanto, los tiempos finales simulados no tienen por qué
reproducir exactamente los publicados. No se modifica el estimador de
espera que usa el cliente en la puerta: hablar de atención, percepción y
registro como tres procesos distintos sigue siendo deliberado.

## Perfiles

| Perfil | Cambio sobre la referencia |
| --- | --- |
| historico | ninguno |
| caja_santa_fe | ley triangular anterior, con multiplicadores de contexto intactos |
| barra_variable | sigma .55, preserva la esperanza del ruido histórico antes de límites/retroalimentación |
| sin_secuenciar | desactiva agrupación de dos artículos iguales |
| estacion_lenta | límite de ocupación de estación 90 s en vez de 45 |
| especializacion | alterna factores .8/1.25 para espresso/leche entre baristas por identidad |
| tareas_en_ocio | tareas auxiliares solo cuando el servicio no las requiere primero; no cambia la demanda de trabajo |

Salvo la forma y los parámetros de la ley de caja, los perfiles son pruebas
de sensibilidad, **sin pesos de probabilidad ni pretensión empírica**.
El perfil de especialización no es un modelo de profesionales vs estudiantes:
asigna habilidades cruzadas, no cambia salarios, calidad o horarios.
En los casos cuya política ya es ocio el último perfil es un control idéntico.

## Traza para el evaluador

Con `"traza_servicio": true` se produce `verdad/<caso>/servicio_real.csv`:
fecha, identidad sintética, puesto al empezar, actividad, inicio y fin
en segundos y unidades. Incluye intentos de cobro presencial, lotes de
barra (unidades por lote, no duraciones duplicadas por cada artículo),
orientación, trabajo auxiliar, preparación/servicio del café de lote y
formación. No se publica en tablas de la API ni en datos del investigador.
El historial de turno real incluye presencia, tiempo ocioso, pausas y
prolongaciones; los segundos de tareas son asignaciones del simulador y no
constituyen una medición empírica de ocupación. Las pausas se observan en
incidentes cuando existe variación de equipo. El residuo entre horas de
turno y horas de trabajo trazado no equivale a capacidad disponible:
también incluye espera, pausas, cambios de rol e intervalos sin demanda.
Los cobros remotos no se imputan como trabajo presencial.

No se reconstruyen las tareas físicas a partir de timestamps administrativos.
La prueba de traza comprueba que activarla no cambia ni registros públicos
ni estados de verdad preexistentes.

## Generación y diagnóstico

```bash
python -m sdsc.generar_servicio --semilla 1234 --salida /tmp/servicio
python -m sdsc.generar_servicio --semilla 1234 --salida /tmp/cruce \
  --clientela historico retorno_debil --llegadas historico grupos_portland
python -m herramientas.diagnostico_servicio
```

35 configuraciones por defecto (5 barrios × 7 perfiles); el segundo comando
genera 140. Se conserva el emparejamiento por barrio y por capa de las fases
anteriores. La semilla 1234 es pública como ejemplo y no debe utilizarse
para un examen ciego. El generador crea configuraciones y manifiesto privado,
no materializa automáticamente los 140 años; se verificó su construcción.

Diagnóstico público: 14 simulaciones (dos barrios × siete perfiles;
1–28 enero 2024, mismo caso y semilla de cada barrio, calentamiento
habitual). P90 de espera desde entrada hasta entrega, solo compras
presenciales; conteos de salida presencial; caja incluye intentos;
segundos de barra por unidad calculados a partir de lotes, incluidos
reprocesos. El contraste altera la historia desde el calentamiento,
no es una intervención congelada a partir del 1 de enero.

### Roma

| Perfil | Compras | Desiste puerta | Abandona fila | P90 espera min | Mediana caja s | P90 caja s | Barra s/unidad | Lotes dobles | Deuda final h |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| historico | 4372 | 41 | 91 | 9.36 | 67.16 | 96.96 | 68.21 | 346 | 27.05 |
| caja_santa_fe | 3832 | 31 | 127 | 11.13 | 112.52 | 188.44 | 69.11 | 274 | 27.18 |
| barra_variable | 4299 | 50 | 86 | 9.91 | 67.18 | 97.42 | 68.7 | 312 | 27.07 |
| sin_secuenciar | 4320 | 42 | 87 | 9.51 | 66.95 | 97.23 | 69.73 | 0 | 27.43 |
| estacion_lenta | 4371 | 46 | 91 | 9.35 | 66.93 | 96.88 | 68.62 | 319 | 27.12 |
| especializacion | 4107 | 38 | 80 | 9.92 | 67.03 | 96.86 | 73.42 | 328 | 27.53 |
| tareas_en_ocio | 4749 | 56 | 3 | 8.81 | 67.41 | 97.25 | 68.9 | 376 | 43.82 |

### Reforma

| Perfil | Compras | Desiste puerta | Abandona fila | P90 espera min | Mediana caja s | P90 caja s | Barra s/unidad | Lotes dobles | Deuda final h |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| historico | 4021 | 126 | 76 | 6.81 | 66.87 | 97.21 | 66.7 | 231 | 0.33 |
| caja_santa_fe | 3215 | 57 | 145 | 8.28 | 112.45 | 187.62 | 66.6 | 171 | 0.33 |
| barra_variable | 3900 | 111 | 78 | 7.1 | 66.93 | 97.26 | 65.47 | 231 | 0.33 |
| sin_secuenciar | 3977 | 122 | 73 | 6.95 | 66.83 | 97.14 | 67.95 | 0 | 0.33 |
| estacion_lenta | 4068 | 113 | 79 | 6.71 | 67.02 | 96.92 | 67.21 | 183 | 0.33 |
| especializacion | 3881 | 110 | 68 | 7.13 | 66.62 | 96.66 | 69.85 | 209 | 0.33 |
| tareas_en_ocio | 4541 | 110 | 11 | 6.47 | 66.69 | 97.4 | 66.7 | 267 | 0.33 |

Al cambiar la ley de caja, las compras presenciales caen 12.4 % en Roma y
20.0 % en Reforma; las horas de turno de caja casi no cambian. El trabajo
directo de caja pasa de 86.39 a 128.90 h y de 79.36 a 107.47 h,
respectivamente. No es el efecto de una sola demora aislada: cambian ventas,
colas, experiencia, demanda posterior e inventario.

En Roma, las horas de turno históricas de caja/barra son 342.32/478.40 h;
de ellas, se trazan 86.39/152.04 h de servicio directo y 14.00/58.60 h de
tareas auxiliares. En la alternativa ocio, las compras suben 4372 a 4749,
pero la deuda final de trabajo secundario pasa de 27.05 a 43.82 h. En
Reforma la deuda final queda en .33 h en ambas políticas. La deuda no
retroalimenta todavía la calidad o el riesgo de fallo de la máquina; no
concluir que aplazar trabajo sea una política económicamente favorable
a largo plazo. Tampoco se estimó una relación causal real.

### Qué sigue faltando medir

- Separar duración de tomar pedido, dudas del cliente, pago y excepciones.
  Identificar compras con grupos grandes y no solo transacciones.
- Para cada receta, medir manos, máquina, solapamiento, limpieza de equipo
  y entrega. Conservar identidad del operario, intervalos y demanda.
- Historial de formación y experiencia por tarea, descontando mix de productos.
- Actividades de apoyo, pausas, fallas, reabastecimiento y cierre
  administrativo: su duración y qué recursos bloquean en la práctica.
- La deuda auxiliar debe contrastarse con indicadores posteriores de
  mantenimiento, higiene, faltantes y servicio antes de introducir un bucle.

Compatibilidad: SHA-256 de los registros y verdad en ventanas de siete días
con calentamiento en caso-01, vivo-roma y vivo-reforma idénticos antes y
después. Las variantes nuevas quedan desactivadas por defecto.
