# SDSC: llegadas y grupos — fase 2

Se conserva la fase de clientela (GitHub `2085b47f181833a06473d470498cc6f3cda65692`)
y la versión histórica. Las nuevas opciones están desactivadas salvo que se
seleccionen explícitamente. No se reescriben casos ni registros históricos.

## Qué está medido

Broadway, Legg y Broadway (2018), [Coffeehouses and the Art of Social Engagement: An Analysis of Portland Coffeehouses](https://doi.org/10.1111/gere.12253).
[Texto consultado, tabla 5](https://www.researchgate.net/publication/318132249_Coffeehouses_And_The_Art_Of_Social_Engagement_An_Analysis_Of_Portland_Coffeehouses).
El trabajo describe observaciones en cuatro cafeterías. Se distingue tamaño
del grupo que entra de personas sentadas (tablas 5 y 6). Los recuentos de
grupos entrantes de la tabla 5 son:

| Periodo | 1 | 2 | 3 o más | Total | % solos |
| --- | ---: | ---: | ---: | ---: | ---: |
| Laborables | 578 | 84 | 9 | 671 | 86.14 |
| Fin de semana | 307 | 91 | 22 | 420 | 73.10 |
| SDSC anterior (probabilidad) | 59 % | 28 % | 13 % | — | 59 |

La distribución observada de Portland es una alternativa respaldada por datos
de ese lugar y periodo, **no** una estimación para CDMX. El artículo no
desagrega 3 y 4 en esta tabla. Para generar grupos de 1 a 4 se conserva la
proporción histórica 9:4 dentro de 3+, claramente identificada como supuesto;
no se modelan grupos de 5 o más en este perfil. No se usan personas sentadas
para calibrar la distribución de llegada. Tampoco se traslada la proporción
de pedidos para llevar a una probabilidad por grupo.

Los referentes de `docs/variacion.md` (Edimburgo, 159 días; Francia, 600 días)
se mantienen. Allí se informa dispersión de tickets por media hora de 1.14 y
1.66, respectivamente, frente a 1.08–1.26 en los antiguos mundos vivo. Son
resultados del trabajo anterior, no recálculos de esta fase. Los tickets
no identifican llegadas, ráfagas, distribución de grupos ni desistimientos.
No se fija una tasa Poisson ni se estima el tamaño de una ráfaga con estos datos.

## Auditoría del mecanismo actual

| Parámetro / supuesto | Estado anterior | Tratamiento |
| --- | --- | --- |
| Tamaño grupo | 59/28/9/4 % cada día, todos los tipos | Configurable por día; alternativa Portland |
| Demanda latente | logit normal -4.35, sigma 1 | Configurable, sin recalibrar |
| Hora de cada visita | ruido normal sigma .42 h (25.2 min) | Configurable |
| Hora de tarde | media 17.9 h, sigma .9 h | Configurable |
| Horario por tipo, mezcla, tarde, fines de semana | urbano/histórico | Conservado; coeficientes supuestos |
| Variación diaria, franja, ráfagas | ya configurables en variacion.py | Conservadas; controles de sensibilidad |
| Paso peatonal y captación | barrio.paso y barrio.captacion | Conservados; requieren conteos de puerta y calle |
| Grupo por ocasión | se sortea cada día, no es relación social persistente | Conservado, no inferido |
| Máximo una visita al día por responsable | estructural | Limitación pendiente, no corregir sin evidencia |

Encontramos además una consecuencia de las ráfagas históricas: desplazan la
hora de llegada **antes** del filtro de apertura/cierre; así pueden crear o
quitar una oportunidad de visita por cruzar el límite del horario. El perfil
`rafagas_conservan_horario` mantiene la elegibilidad previa: si un
desplazamiento cambia de lado del límite, se conserva la hora original.
No es una afirmación sobre cómo decide la gente; es un rival estructural
para separar concentración temporal de generación/destrucción de demanda.
No conserva la conducta futura si cambia la experiencia, ni conserva
la cuenta de peatones por intervalo. El perfil histórico sigue intacto.

## Variantes privadas

| Escenario | Cambio respecto a la configuración base |
| --- | --- |
| historico | ninguno |
| grupos_portland | distribución por tipo de día según tabla 5 |
| sin_rafagas | elimina la sincronización, conserva variación diaria y por franja |
| rafagas_conservan_horario | preserva elegibilidad de cada oportunidad durante desplazamientos |
| hora_concentrada | sigma diario por persona .15 h (9 min) |
| hora_dispersa | sigma diario .85 h (51 min) |

Los últimos dos valores son contrastes de sensibilidad, no cuantiles empíricos.
`sdsc/llegadas.py` valida los parámetros; el orden de azar en población y
Local se conserva. Los perfiles no tienen pesos probabilísticos.

```bash
# 5 barrios x 6 variantes de llegadas = 30 configuraciones
python -m sdsc.generar_llegadas --semilla 1234 --salida /tmp/llegadas

# 5 barrios x 6 variantes x 3 perfiles de clientela = 90
python -m sdsc.generar_llegadas --semilla 1234 --salida /tmp/cruce \
  --clientela historico retorno_debil retorno_fuerte
```

La semilla 1234 es un ejemplo público, no de examen. Las configuraciones,
manifiesto y verdad son privados del evaluador. Se conserva la derivación
por barrio y capa de generar_clientela. La API y tablas públicas no cambian.

## Diagnóstico

`python -m herramientas.diagnostico_llegadas` corre seis mundos conocidos
de Roma, 1–28 enero de 2024. Compara grupos que llegan (excluye delivery),
personas, compras grupales y pérdidas por mecanismo. Se calcula además
dispersión Pearson de conteos de grupos por celda día-de-semana/media hora,
incluyendo ceros en el horario y excluyendo celdas con media cero. Esta
medida no es directamente equiparable a la dispersión de tickets de
`docs/variacion.md`, que usó otro protocolo. Se comparan niveles absolutos
de cada mundo con cautela: cambios de grupos pueden afectar demanda futura
por experiencia, inventario, mesas y ventas. No es una prueba ciega ni
una validación externa.

## Siguiente medición para calibración local

- Registrar en puerta: instante, tamaño de grupo, entra/desiste (sin PII),
  distinguiendo peatones de llegadas interesadas.
- Contrastar sensores, grupo y ticket; no tratar filas POS como llegadas.
- Medir a escalas 1, 5, 15, 30 min y por tipo de día, incluyendo intervalos
  sin visitas; separar variación de intensidad de llegadas simultáneas.
- Medir tiempos de caja y barra y abandonos con censura; no estimar
  paciencia de compradores solamente.
- Contrastar candidatos de llegadas con periodos nuevos y varias cafeterías.
  Antes de ajustar capacidad, separar agrupamiento, tasa, servicio y demanda.

### Resultado diagnóstico (semilla y caso públicos, no ciego)

| Escenario | Grupos | Personas | Compras grupales | Sin mesa | Desiste puerta | Abandona fila | Dispersión 30 min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| historico | 5371 | 8450 | 4372 | 791 | 41 | 91 | 1.705 |
| grupos_portland | 5840 | 7052 | 4719 | 956 | 26 | 89 | 1.713 |
| sin_rafagas | 5531 | 8725 | 4483 | 839 | 44 | 88 | 1.562 |
| rafagas_conservan_horario | 5340 | 8405 | 4354 | 781 | 53 | 88 | 1.672 |
| hora_concentrada | 5440 | 8574 | 4465 | 807 | 43 | 55 | 1.586 |
| hora_dispersa | 5329 | 8393 | 4384 | 723 | 36 | 112 | 1.688 |

En el perfil Portland los grupos suben de 5371 a 5840 (+8.7 %), pero las
personas bajan de 8450 a 7052 (-16.5 %). Los grupos sin mesa suben de 791 a
956; el sistema reserva una mesa al grupo, no a cada persona y no permite
compartirla. No atribuir toda la diferencia a esa regla: la experiencia y
la demanda futura cambian también. Los porcentajes simulados de grupos que
llegan solos fueron 86.02 % laborables y 74.12 % fin de semana (perfil
histórico: 59.19 % y 59.33 %). Esto comprueba que el escenario altera el
patrón esperado, no que represente la clientela de Roma real.

Las ráfagas son solo una parte del agrupamiento temporal: al eliminarlas
la dispersión de grupos sigue siendo 1.562, contra 1.705 en histórico.
No se puede atribuir toda la sobredispersión a ráfagas. Tampoco se afirma
que los incrementos de sigma produzcan cambios monótonos en capacidad.

### Compatibilidad y pruebas

Los registros de `caso-01`, `vivo-reforma` y `vivo-roma` en una ventana de
siete días (con calentamiento) conservan su SHA-256 respecto a la fase 1.
La prueba histórica `test_movimientos` tenía una dependencia de las
innovaciones aleatorias prospectivas: en la fase 1, la semilla 69 ya
reproduce el fallo. Se fija la semilla 0 únicamente en esa prueba para
examinar el movimiento de un empleado presente, sin alterar su contrato,
sus aserciones ni el comportamiento productivo de SDSC.
