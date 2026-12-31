# SDSC: mantenimiento, condición operativa y calidad — fase 4

Fase anterior: servicio y capacidad productiva (ae0b08b). No altera los
casos históricos, las tablas del investigador ni Buffalo/OpenModelica.

## Antecedentes y límites

1. Apiletti y Pastor (2020), [Correlating Espresso Quality with Coffee-Machine Parameters by Means of Association Rule Mining](https://doi.org/10.3390/electronics9010100),
   secciones 3 y 6.2. Estudio experimental de 1,080 extracciones: 540 por
   grupo, uno con limpieza entre extracciones y otro sin ella; 27
   combinaciones de presión, molienda y cantidad. Encuentra diferencias de
   asociación entre presión, tiempo y caudal. Los indicadores miden
   extracción, no preferencia sensorial ni recompra. La asignación de
   limpieza por grupo es también una posible confusión física. No permite
   estimar un porcentaje de pérdida de calidad percibida o una curva
   temporal de acumulación.
2. Manual profesional [Linea PB, La Marzocco](https://lamarzoccousa.com/documents/linea-pb-manual/),
   capítulos 6 y 8; [lista de mantenimiento profesional Strada](https://lamarzoccousa.com/wp-content/uploads/2016/08/strada_12_month_pm_new.pdf).
   Distinguen limpieza operativa frente a revisión técnica periódica,
   ligada también al uso. Incluyen revisión de caudal, temperatura y
   presión. No especifican la relación causal cuantitativa entre minutos
   de trabajo omitidos y demora de extracción o frecuencia de fallos.
3. [Water quality for Espresso coffee](https://www.sciencedirect.com/science/article/pii/S0308814609004725)
   (resumen/extractos disponibles, no texto completo) describe la
   incrustación como un problema de equipos, pero no encuentra diferencias
   de tiempo de preparación entre sus aguas analizadas. No se supone
   que toda dureza o residuo produzca necesariamente una demora.
4. Thun (2004), [Modelling Modern Maintenance](https://proceedings.systemdynamics.org/2004/SDS_2004/PAPERS/251THUN.pdf),
   y Sterman (2013), [Stumbling towards Sustainability](https://mitsloan.mit.edu/shared/ods/documents?DocumentID=4341),
   figura 5, documentan estructuras de realimentación y demoras de
   mantenimiento. La trampa de capacidad incluye reparaciones urgentes,
   menos prevención y más defectos; son antecedentes de estructura
   en otros dominios. No suministran coeficientes para cafeterías.

## Separación ontológica

- La **deuda de trabajo** preexistente es un nivel en segundos de tareas
  pendientes. Sus entradas son obligaciones programadas y sus salidas
  trabajo realizado. Una hora de deuda no es una hora de avería.
- La **carga residual** nueva es un índice adimensional reversible [0,1]
  de condición operativa, agregado para la máquina; no es masa de sarro,
  daño irreversible, inocuidad alimentaria ni probabilidad de avería.
- La entrada a carga residual depende de extracciones iniciadas
  (incluyendo reprocesos). La salida depende del trabajo asignado a
  mantenimiento, no de todas las tareas ni de la deuda sin realizar.
- El tiempo adicional de estación y la calidad percibida son auxiliares
  distintos; cada uno se puede desconectar. La calidad del producto no
  es la satisfacción por esperar poco.

En SDSC el rubro genérico "mantenimiento" sirve como proxy de tiempo
de cuidado de máquina; no se distingue purga por extracción, limpieza
diaria, descalcificación ni reparación profesional. No se usa la
limpieza de salón como si fuese limpieza de la máquina. La deuda de
mantenimiento se conserva aunque el índice ya se haya recuperado.

## Estructura propuesta (hipótesis)

```mermaid
flowchart LR
    U[Extracciones] -->|+| A[Acumulación]
    A --> D[Carga residual]
    M[Mantenimiento realizado] -->|+| R[Recuperación]
    D -->|+| R
    R -->|−| D
    D -->|+ demora| T[Ocupación de estación]
    T -->|+| W[Presión de servicio]
    W -->|− bajo política de ocio| M
    D -->|− demora| Q[Calidad percibida del espresso]
    Q -->|+| C[Retorno de clientes]
    C -->|+| U
```

R1: en política de ocio, más carga puede elevar el tiempo de servicio y
reducir el tiempo de mantenimiento, reforzando carga. B1: el mantenimiento
reduce carga; B2: menos retorno reduce el uso. La demanda no es constante,
y pueden dominar otros bucles. El antecedente de la trampa de capacidades
incluye fallas correctivas; aquí **no** se incorpora todavía ese vínculo.

### Actualización diaria

Con n estaciones instaladas, e extracciones y m minutos de mantenimiento,
d es el nivel al inicio, E y M son escalas de acumulación y recuperación:

- incremento a = (1-d) × (1-exp(-e/(n E)))
- recuperación r = (d+a) × (1-exp(-m/(n M)))
- nivel siguiente d' = d + a - r

La condición que se usa en toda la jornada es la de apertura. El
mantenimiento realizado hoy solo modifica la condición del día siguiente.
La aproximación agrega el uso y cuidado de todo el día en ese orden;
no simula una purga inmediata entre dos bebidas. Se conserva balance y
acotación; con uso cero y cuidado positivo el estado disminuye, con
cuidado cero y uso positivo crece, con ambos cero se conserva.

Para solicitudes que usan estación, el tiempo extra es ocupación base ×
d × demora_max. Se añade tanto a la ocupación real de estación como a
la duración del lote (supuesto: el barista no puede reutilizar ese
intervalo). No se multiplica el tiempo total de preparación, no se cambia
la caja, alimentos, bebidas sin estación ni café de lote. El contador
extracciones usa las demandas de estación del menú. El número instalado
es el de la configuración original, no se deducen capacidades temporales
por averías. No hay identidades/evolución separadas por máquina.

Para un grupo que recibe alguna bebida de espresso, se multiplica su
calidad diaria exógena por 1-d × perdida_calidad_max. Se actualiza la
memoria y el hábito ya existentes, solo tras la compra/entrega; un grupo
de alimentos o café de lote exclusivamente conserva su calidad anterior
al mecanismo. No se confunde índice técnico con porcentaje de clientes
insatisfechos, no aumenta automáticamente la frecuencia de reprocesos.

## Configuraciones opcionales

| Perfil | Cambio |
| --- | --- |
| historico | sin condición nueva |
| sin_efecto | nivel y balance privados, sin consecuencias |
| solo_tiempo | demora_max .5 |
| solo_calidad | perdida_calidad_max .25 |
| ambos | ambos canales anteriores |
| acumulacion_lenta | ambos canales, escalas E y M triplicadas |

E=2500 extracciones por estación, M=180 min por estación, estado inicial 0
antes del calentamiento habitual. Todos los parámetros numéricos son
**sensibilidades no calibradas**, no provienen de las publicaciones. Los
valores .5/.25 son máximos del efecto sobre tiempo de ocupación/índice de
calidad, no penalizaciones fijas ni porcentajes estimados de ventas. El
perfil lento conserva aproximadamente la relación de escalas bajo tasas
constantes (no exactamente el equilibrio de una actualización discreta).
No se atribuyen probabilidades a perfiles. No hay nuevo azar: se preserva
la estructura de semillas de las fases previas.
La tasa de averías externa y su duración siguen siendo las de variacion.py,
no se añaden fallas extra ni se cambian reglas previas.

## Evaluación y generación

```bash
python -m sdsc.generar_deterioro --semilla 1234 --salida /tmp/deterioro
python -m sdsc.generar_deterioro --semilla 1234 --salida /tmp/cruce \
  --clientela historico retorno_debil --llegadas historico grupos_portland \
  --servicio historico caja_santa_fe
python -m herramientas.diagnostico_deterioro
```

30 configuraciones por defecto (5 zonas × 6 perfiles); 240 en el ejemplo
cruzado. Se verifica construcción y manifiesto, no ejecución de los 240
años. Semilla de ejemplo pública. Las semillas de examen se eligen aparte.

La tabla `verdad/<caso>/condicion_real.csv` registra estado inicial/final,
incremento, recuperación, extracciones, mantenimiento completado,
deuda, tiempo de estación agregado extra, grupos expuestos y factor de
calidad. No aparece en registros públicos ni API. Para un investigador
real se requeriría una fuente observable independiente de estos estados.

Diagnóstico público (no ciego): 14 corridas de 1 enero–31 marzo de 2024.
Roma: cinco perfiles con y sin restricción. Reforma: sin efecto y ambos.
En ambos brazos, base diagnóstica con ventana de mantenimiento 16–20 h
durante todo el calentamiento y la observación. En el brazo restringido
se permite mantenimiento solo 19.95–20 h durante febrero; en marzo se
restaura la ventana, sin modificar horas contratadas, obligación diaria
ni el resto de tareas. Los domingos la tienda cierra antes de esa
ventana, en ambos brazos. Es una intervención sintética sobre
disponibilidad de tiempo, no prueba en un negocio. La regla de prioridad
de tareas sigue siendo la del caso. Comparar dentro de cada perfil:
entre perfiles ya cambia el calentamiento, no solo febrero.
Se contrasta la huella de visitas, estado, actividad y operación hasta
31 de enero para cada par. P90 de espera de compras presenciales; el
factor de calidad es promedio de días, no de clientes.

## Resultados reproducibles del diagnóstico

Las 14 corridas terminaron y los 7 pares tuvieron huella de enero idéntica.
Cada celda muestra control → restricción. Carga y calidad son índices,
no mediciones físicas; las compras son grupos presenciales que compraron.

| Zona / perfil | Carga al final de febrero | Mantenimiento feb. (h) | Carga al final de marzo | Compras feb. | Compras marzo |
| --- | ---: | ---: | ---: | ---: | ---: |
| roma / sin_efecto | 0.293 → 0.773 | 16.92 → 0.36 | 0.327 → 0.311 | 4231 → 4310 | 4728 → 4288 |
| roma / solo_tiempo | 0.290 → 0.770 | 16.92 → 0.24 | 0.321 → 0.304 | 4116 → 4143 | 4613 → 4161 |
| roma / solo_calidad | 0.274 → 0.741 | 16.92 → 0.33 | 0.309 → 0.284 | 3855 → 3839 | 4363 → 3804 |
| roma / ambos | 0.276 → 0.748 | 16.92 → 0.20 | 0.301 → 0.279 | 3798 → 3763 | 4239 → 3698 |
| roma / acumulacion_lenta | 0.279 → 0.501 | 16.92 → 0.22 | 0.293 → 0.251 | 3761 → 3786 | 4283 → 3783 |
| reforma / sin_efecto | 0.441 → 0.821 | 9.67 → 0.23 | 0.452 → 0.425 | 4397 → 4422 | 4896 → 4575 |
| reforma / ambos | 0.400 → 0.778 | 9.67 → 0.16 | 0.411 → 0.378 | 3628 → 3565 | 4032 → 3712 |

La recuperación física no implica recuperación inmediata de demanda.
En Roma, incluso sin efectos de condición, la restricción incrementa las
compras de febrero en 79 y las reduce en marzo en 440 frente al control.
La deuda se paga más tarde y cambia la competencia por el tiempo del personal.
En ambos canales, Roma duplica aproximadamente el tiempo adicional de
estación de febrero (9.18 a 18.52 h) y la calidad relativa media cambia
de 0.9322 a 0.8625. En marzo la condición se recupera, pero las compras
no. No atribuir toda esa pérdida a deterioro: existe el efecto de
reprogramación de tareas y los caminos interactúan. Ni siquiera se
demuestra una ventaja económica de una política con estos parámetros.
No se han ajustado parámetros a estos resultados. Son siete pares de
diagnóstico público, no una evaluación poblacional ni calibración externa.
El detalle íntegro se conserva en [deterioro-diagnostico.json](deterioro-diagnostico.json).

## Verificaciones de ingeniería

106 pruebas de la suite completa en verde. Huellas de los resultados
históricos de caso-01, vivo-roma y vivo-reforma iguales antes y después
de la modificación. No se ejecutaron los 240 años posibles del cruce.
