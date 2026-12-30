# Variación: días buenos, días malos y gente con vida propia

Clave opcional `variacion` en un caso. Sin ella, el motor da exactamente lo mismo que antes. Los cinco `vivo-*` parten de los `rico-*` y agregan estos mecanismos.

```powershell
python -m sdsc.generar casos/vivo-reforma.json casos/vivo-del-valle.json casos/vivo-universitaria.json casos/vivo-roma.json casos/vivo-hospital.json
python -m unittest discover -s tests
```

## Mecanismos

| Clave | Qué hace | Sustento |
|---|---|---|
| `dia` | Factor común a todos los clientes, que se parece al del día anterior | Variación de tickets medida en dos negocios reales |
| `franja` | Otro factor cada 30 minutos | Ajustado junto con `rafagas` a la variación de tickets |
| `rafagas` | Parte de la gente llega junta (salida de clase, junta, elevador) | Variabilidad de tickets medidos; mecanismo y tamaño de ráfagas hipotéticos |
| `fechas` | Multiplica un día del calendario, `MM-DD` | 14 de febrero, 1.34: transacciones en restaurantes, [BBVA Research](https://www.bbvaresearch.com/wp-content/uploads/2026/02/San_Valentin_en_Mexico.pdf). Trasladarlo a cafeterías es un supuesto |
| `clientes` | Cada mes una parte de la gente se muda y llega otra sin hábito | Hipótesis, 3 % mensual |
| `equipo` | Ritmo distinto cada día, prisa con cola, cansancio, pausa de 30 min, descanso semanal, enfermedades de varios días | Referencias de pausa y descanso: [LFT, arts. 63 y 69](https://www.ingenieria.unam.mx/herescas/general/legislacion/LFT_para_SR.pdf). Prisa y cansancio: dirección según [Delasay et al.](https://sites.ualberta.ca/~aingolfs/~/documents/LEST_EJOR_Dec18.pdf). Los tamaños son hipótesis |
| `fallas` | Una estación de espresso se descompone un rato | Hipótesis |
| `rehacer` | Una bebida se prepara dos veces y gasta insumos dos veces | Hipótesis |
| `lote` | El encargado hace menos tazas, o suspende, si casi todo se tira | Hipótesis |

A solas en un puesto, la pausa se interrumpe si alguien espera. `verdad/vivo-*/incidentes.csv` guarda fallas, bebidas rehechas y minutos de descanso logrados. No se entrega al investigador. Las pausas pueden quedar incompletas; no se afirma cumplimiento de descansos. Los cambios de plantilla se aplican antes de generar relevos de descanso. Las personas que se mudan no transfieren su historial de los últimos 28 días ni su afinidad de pago al nuevo ocupante del lugar.

## Contra qué se midió

[The Bread Basket](https://github.com/yortos/bakery), Edimburgo (159 días), y una [panadería francesa](https://github.com/anaya33/transaction-pattern-analysis) (600 días). Cada día se compara con el mismo día de la semana siguiente, para quitar calendario y tendencia. `Φ` es la varianza entre lo que daría el puro azar: 1 es Poisson.

| | Edimburgo | Francia | `rico-*` | `vivo-*` |
|---|---:|---:|---:|---:|
| Variación propia del día | 10 % | 14 % | 1–9 % | 9–14 % |
| Φ por media hora | 1.14 | 1.66 | 0.82–0.89 | 1.08–1.26 |
| Parecido con el día anterior | 0.15 | 0.61 | 0.09–0.30 | 0.21–0.34 |

La demanda de cada `vivo-*` se reajustó para vender lo mismo que su `rico-*`. Así se busca comparar volúmenes similares; las demás dinámicas también cambian. Las referencias son horas de tickets registrados, no tiempos observados de entrada; no identifican por separado la llegada de clientes, sus abandonos o el servicio. Los valores de la tabla son los obtenidos por Claudio antes de las dos correcciones de integración.

## Semillas por capa

```json
"semillas": {"poblacion": 41101, "demanda": 7, "equipo": 7}
```

Capas: `poblacion`, `clima`, `demanda`, `clientes`, `equipo`, `operacion`, `registro`. La que falte usa `semilla`. Con `poblacion` fija y lo demás distinto se obtiene la misma población inicial con otra realización del año. En los casos urbanos, el clima histórico es fijo: variar la semilla de clima no lo reemplaza. Los cambios de semilla no constituyen un contrafactual causal; para comparar acciones se conservan las mismas semillas y el mismo pasado.

## Límites

Son panaderías europeas, no cafeterías mexicanas: fijan un orden de magnitud, no el valor de la CDMX. No hay datos reales detrás de fallas, mudanzas, bebidas rehechas ni ritmo diario. Falta lluvia por hora, alza de precios en el año, eventos por zona y renuncias del personal.

Un cambio que deja visitas sin desenlace al cierre (por ejemplo, elimina la única cobertura de barra de la tarde) se rechaza explícitamente: aún no se modelan devolución, reembolso o cierre anticipado por falta total de cobertura. Los experimentos de plantilla deben conservar cobertura suficiente.

## Comprobación de la integración

Las cinco historias `vivo-*` se simularon durante los 366 días de 2024 y se comprobaron los balances de inventario, la conservación de tazas por lote y los desenlaces de las visitas. Los archivos de datos y de verdad de los cinco `rico-*` se regeneraron y coincidieron byte a byte con la versión previa al parche. Adicionalmente, un cambio de plantilla con cobertura desde el 8 de enero conservó idéntico el prefijo anterior en visitas, turnos, ventas, inventario, fila, gestión, operación, incidentes y estados diarios; el cambio sí modificó los turnos posteriores.

Estas cinco historias son referencias de desarrollo, no casos ciegos. Para una investigación externa: entregar los registros de `datos/` únicamente, reservar la configuración y `verdad/` al evaluador y mantener las mismas innovaciones diarias entre la alternativa de control y la intervenida. Si se dispone de un pasado ya observado, usar nuevas innovaciones sólo después de ese pasado; no cambiar la semilla de toda la historia retroactivamente. Las semillas del examen se elegirán después de congelar la cuenta del investigador. Que el investigador conozca la familia de mecanismos impide llamar a esto ciego respecto a la estructura; las realizaciones futuras sí pueden mantenerse desconocidas.
