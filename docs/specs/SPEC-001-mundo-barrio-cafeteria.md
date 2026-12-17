# SPEC-001 · Mundo sintético barrio–cafetería: contrato público, procedencia y calibración

| Campo | Valor |
| --- | --- |
| Estado | Borrador |
| Versión | 0.1 |
| Fecha | 17 de diciembre de 2026 |
| Autoriza implementación | No. Solo una versión aprobada la autoriza |
| Consumidor previsto | Buffalo-Lab, mediante un importador que aún no existe (sección 13) |
| Antecedente | Contrato público del mundo `caf-411eee5c4607` y SPEC-005 de Buffalo-Lab, commit `c95babe` |

## 1. Propósito

Faltan datos reales de cafetería con detalle suficiente para probar investigaciones de dinámica de sistemas. Esta especificación define un mundo sintético que los sustituye **como banco de pruebas, no como evidencia sobre cafeterías reales**.

El mundo combina cuatro capas:

| Capa | Qué contiene | Quién la ve |
| --- | --- | --- |
| 1. Barrio | Personas con rutinas, presupuesto, paciencia y memoria, que deciden si van, adónde y si vuelven | Custodio |
| 2. Barra | Caja, personal multitarea, equipo, recetas e inventario, simulados por eventos | Custodio |
| 3. Observación | Registros incompletos e imperfectos de lo que ocurrió en las capas 1 y 2 | Investigación |
| 4. Verdad reservada | Eventos, estados, parámetros y mecanismos activos | Custodio |

La investigación recibe únicamente la capa 3. Así se puede preguntar qué se infiere con los datos disponibles y qué medición adicional vuelve distinguibles las explicaciones rivales.

## 2. Alcance

**Incluye:** las entidades y la semántica pública del mundo; las familias de mecanismos; los observables y sus defectos; las intervenciones; el protocolo de entregas; la definición operativa de acierto; y las reglas de procedencia y calibración.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Ecuaciones, parámetros, semilla y mecanismos activos de un caso de evaluación | Custodio, fuera de este repositorio |
| Lenguaje, librerías y diseño interno del generador | Especificación de implementación posterior |
| Importador, modelos e hipótesis de Buffalo-Lab | Buffalo-Lab |
| Validez en una cafetería real | Requiere datos y ensayos de campo |
| Descarga o redistribución de datasets de terceros | Procedimiento posterior, tras revisar licencias (R27) |

## 3. Actores e independencia

| Actor | Hace | No debe |
| --- | --- | --- |
| Autor del contrato | Redacta esta especificación | Elegir la configuración de un caso de evaluación |
| Custodio | Implementa el mundo de evaluación, elige y guarda la configuración, entrega datos y evalúa en privado | Revelar la capa 4 antes del cierre |
| Proponente | Formula hipótesis, modelos y predicciones | Ver el generador de evaluación o su configuración |
| Investigador | Confirma, decide y aprueba cada solicitud | — |

**R01. Dos clases de caso.** Todo caso debe declararse `desarrollo` o `evaluacion`. En uno de desarrollo todo puede ser público y sus resultados no cuentan como evaluación. En uno de evaluación, la configuración, la semilla, el código del generador y la capa 4 deben permanecer fuera de este repositorio y del contexto del proponente hasta el cierre.

**R02. Casos contaminados.** Un caso cuya causa se haya comentado con el proponente debe clasificarse como `desarrollo`. El ejemplo "se despidió a un barista de la mañana y se perdieron oficinistas recurrentes" ya está en esa situación.

**R03. Compromiso previo.** Antes de la primera entrega, el custodio debe publicar los SHA-256 de la configuración, del generador y de los criterios privados de evaluación. El hash es verificable si después se revela el contenido; no prueba la fecha ni impide que el custodio conozca la respuesta.

## 4. Mundo declarado

### 4.1 Entidades

| Entidad | Atributos públicos en su definición | Valores en un caso de evaluación |
| --- | --- | --- |
| Persona | Rutina, presupuesto, preferencias, sensibilidad a la espera y al precio, memoria de visitas, vínculos | Reservados |
| Lugar | Casa, trabajo, estudio u otro; distancia al local | Reservados, salvo lo que publique E0 |
| Local focal | Horario, menú, precios, puestos y equipo | Públicos en E0 |
| Alternativas | Otros locales o no comprar | Su existencia es pública; sus cambios, no necesariamente |
| Personal | Puesto, turno y tareas que puede atender a la vez | Plantilla nominal pública; asistencia y velocidad reservadas |
| Equipo | Tipo y número de estaciones | Públicos; su desempeño efectivo, reservado |
| Artículo y receta | Insumos nominales por unidad | Públicos; el consumo efectivo, reservado |
| Pedido | Artículos, persona, marcas de tiempo de cada etapa | Solo lo que exponga la capa 3 |

### 4.2 Tiempo y orden de los eventos

**R04. Dos escalas acopladas.** El mundo debe simular la operación por eventos, con resolución de un segundo o menor, y la evolución de las personas entre días. Al menos un estado acumulado entre días debe influir en la demanda posterior. El horizonte observado debe cubrir como mínimo ocho semanas. *(Decisión de diseño: permite separar el ciclo semanal de un efecto con retraso; puede ampliarse)*

**R05. Recorrido de una visita.** El mundo debe distinguir estos eventos aunque la capa 3 no los muestre:

```text
considera ir → llega → [se va al ver la fila] → espera → [abandona]
→ ordena y paga → preparación (una o más tareas, posiblemente en lote) → entrega → sale → actualiza su memoria
```

Cada persona que llega debe terminar exactamente en uno de tres resultados: no se formó, abandonó o pagó. Un pedido pagado debe terminar entregado, cancelado con registro o pendiente al cierre.

**R06. Demanda no censurada.** El generador debe simular la intención de visita antes de la compra. No debe usar una serie de tickets, real o sintética, como lista de llegadas. *(Un POS no registra a quien se fue sin comprar; usarlo como demanda elimina el abandono)*

### 4.3 Estados acumulados de referencia

Un mundo de agentes no contiene un único diagrama de stocks y flujos. Para poder comparar modelos, se fijan estos agregados:

| Estado | Definición operativa | Entradas | Salidas |
| --- | --- | --- | --- |
| `en_fila` | Personas formadas que no han pagado | Se forman | Pagan o abandonan |
| `en_preparacion` | Pedidos pagados no entregados ni cancelados | Pagos | Entregas y cancelaciones |
| `recurrentes` | Personas con al menos `k` compras en los últimos `n` días | Alcanzan `k` | Bajan de `k` |
| `inventario[i]` | Existencia física del insumo `i`, en su unidad | Compras recibidas | Consumo y merma |
| `espera_recordada` | Media de la espera que recuerdan quienes ya visitaron el local, en minutos | No es un stock conservado | No es un stock conservado |

**R07. Definiciones cerradas.** E0 debe publicar `k`, `n`, las unidades y el instante de medición de cada estado. No deben cambiar durante el caso.

**R08. Conservación.** Para `en_fila`, `en_preparacion`, `recurrentes` e `inventario`, el custodio debe comprobar en cada paso que el valor final es igual al inicial más entradas menos salidas. Personas, pedidos y lugares de atención deben ser enteros no negativos. Las cantidades continuas de insumo deben usar una tolerancia declarada.

## 5. Familias de mecanismos

| Código | Familia | Neutralización para la ablación (R22) |
| --- | --- | --- |
| `PER` | Capacidad, asistencia o asignación del personal | Mantener el régimen de referencia |
| `MAQ` | Capacidad o disponibilidad del equipo | Mantener el régimen de referencia |
| `INV` | Faltantes de insumo o artículo | Disponibilidad sin interrupción |
| `PRE` | Cambio de precio o de presupuesto | Precio y presupuesto de referencia |
| `CAL` | Cambio en la calidad o consistencia | Calidad de referencia |
| `COM` | Cambio en la competencia | Alternativas de referencia |
| `ENT` | Cambio en rutinas, oficinas, escuelas, clima u obras | Entorno de referencia |
| `SOC` | Transmisión de experiencias entre personas | Sin transmisión |
| `MEM` | La experiencia propia modifica visitas futuras | Decisión sin actualizar memoria |
| `REG` | El registro cambió, aunque el negocio no lo hiciera | Registro de referencia |

**R09. Espacio abierto.** E0 debe decir que puede haber cero, una o varias familias con efecto relevante, y que puede existir un mecanismo fuera de la tabla. No debe revelar cuántas hay ni cuáles. `OTRO` es una respuesta válida si describe un mecanismo y una predicción.

**R10. Control sin cambio.** La colección de casos de evaluación debe incluir al menos uno sin cambio causal relevante en la pregunta planteada. Su existencia es pública; su identidad, no. *(Mide falsas explicaciones)*

**R11. Discriminabilidad comprobada.** Antes de comprometer un caso, el custodio debe comprobar si cada par de explicaciones consideradas puede distinguirse con las entregas y el menú disponibles. Un par indistinguible no invalida el caso, pero debe constar en los criterios privados: ahí la respuesta correcta es abstenerse.

## 6. Observación

### 6.1 Entregas observables

| Código | Contenido | Columnas mínimas | Lo que no muestra |
| --- | --- | --- | --- |
| `POS` | Artículos cobrados | `ticket_id`, `fecha`, `hora_pago`, `articulo`, `cantidad`, `precio_unitario` | Llegada, espera, abandono ni identidad |
| `TUR` | Turnos programados | `fecha`, `persona_id`, `puesto`, `inicio`, `fin` | Asistencia ni trabajo efectivo |
| `INV` | Compras y conteos físicos | `fecha`, `insumo`, `tipo`, `cantidad`, `unidad` | Consumo y merma por separado |
| `COM` | Comandas | `comanda_id`, `fecha`, `hora_emision`, `articulo`, `hora_cierre` | Inicio ni tareas simultáneas |
| `FIL` | Muestreo de fila en ventanas solicitadas | `fecha`, `hora`, `personas_visibles` | Quién abandona y por qué |
| `PUE` | Conteo de entradas | `fecha`, `intervalo`, `entradas` | Quién compra |
| `REC` | Compras de participantes en un programa de recompensa | `socio_id`, `fecha`, `ticket_id` | Personas no inscritas |
| `CTX` | Calendario, clima y cambios visibles del entorno | `fecha`, `tipo`, `descripcion` | Su efecto causal |

El código `COM` de esta tabla es una entrega; el de la sección 5, una familia. En los archivos se escriben `obs:COM` y `mec:COM`; la misma regla vale para `INV`.

**R12. Observar no altera el mundo.** La capa 3 debe calcularse después de las capas 1 y 2. Pedir otra entrega o cambiar sus defectos no debe modificar la historia del mundo. *(Primera versión: no se representa el cambio de conducta al sentirse observado)*

**R13. Defectos declarados por tipo.** Para cada entrega, E0 debe indicar qué defectos son posibles: redondeo, omisión, duplicado, artículo equivocado, desfase de reloj, cierre en lote o cobertura parcial. No debe revelar su magnitud exacta en un caso de evaluación. La entrega debe conservar los defectos sin corregirlos ni señalarlos fila por fila.

**R14. Sin filtraciones.** Ninguna entrega debe contener nombres de mecanismos, identificadores internos, abandonos no observables ni otra variable de la capa 4. Los identificadores deben ser opacos y no deben correlacionar con la configuración.

**R15. Costo y disponibilidad.** E0 debe publicar el costo en puntos y la disponibilidad de cada entrega. Si algo no existe en el caso, el custodio responde `no_disponible`; no debe improvisarlo.

## 7. Intervenciones

| Código | Cambio |
| --- | --- |
| `REF` | Ninguno; control |
| `PER+1` | Una persona más en un puesto y una franja |
| `MAQ+1` | Una estación más de equipo |
| `PRE` | Cambio porcentual de precio en artículos indicados |
| `DISP` | Disponibilidad garantizada de insumos indicados |
| `CAL` | Receta y calidad de referencia garantizadas |

**R16. Menú cerrado.** E0 debe publicar las intervenciones disponibles, sus dosis, duración, costo y presupuesto. Una intervención puede modificar llegadas futuras; el receptor no debe suponer que las llegadas son iguales entre brazos.

**R17. Dos modos de experimento.** E0 debe declarar uno:

- `pareado`: se entregan referencia e intervención, con las mismas condiciones iniciales y los mismos eventos exógenos. Es una ventaja del simulador, inexistente en campo.
- `campo`: solo se entrega el mundo intervenido. La comparación depende del diseño de investigación.

**R18. Aleatoriedad comparable.** En modo `pareado`, cada fuente aleatoria exógena debe tener su propia secuencia, ligada a la entidad o al evento. Una tarea adicional en un brazo no debe desplazar los números aleatorios de las demás entidades.

## 8. Protocolo

| Entrega | Contenido | Condición |
| --- | --- | --- |
| E0 | Contrato del caso, pregunta, definiciones, menús y compromisos | Inicio |
| E1 | `obs:POS` y las entregas gratuitas que indique E0 | Pregunta y explicaciones iniciales registradas |
| E2 | Observaciones adicionales solicitadas | Información faltante y motivo registrados |
| E3 | Solicitud de intervención y predicciones | Aprobación explícita del investigador |
| E4 | Resultado de la intervención | Solicitud sellada |
| E5 | Evaluación privada y, si se decide, revelación de la capa 4 | Conclusión final registrada |

**R19. Solicitud completa.** E3 debe incluir `case_id`, `experiment_id`, `modo`, `intervencion` con dosis, inicio y duración, `metrica`, `ventana` y al menos dos predicciones de explicaciones rivales. Cada predicción debe tener `hipotesis_id`, `familias`, `min`, `max` y `unidad`, con `min ≤ max`. Los intervalos pueden solaparse; el solapamiento debe quedar advertido.

Métricas de la primera versión, siempre calculadas a partir de `obs:POS`: `tickets_total`, `unidades_total` e `ingreso_total`. En modo `pareado`, el valor predicho es intervención menos referencia. En modo `campo`, es el nivel observado durante la ventana.

**R20. Sellado.** El custodio debe guardar el SHA-256 de la solicitud antes de calcular E4 y devolverlo en el resultado. La serialización es JSON UTF-8 con claves ordenadas, separadores `,` y `:`, sin escapar caracteres no ASCII y sin `NaN` ni infinitos. Repetir una solicitud válida devuelve el mismo resultado. Una solicitud mal formada no consume presupuesto.

**R21. Reproducibilidad.** Con el mismo generador, configuración, semilla y solicitud, los archivos entregados deben ser idénticos byte a byte en el entorno declarado por el custodio.

## 9. Qué cuenta como verdad y como acierto

**R22. Causa relevante por ablación.** Para la métrica `M` de la pregunta, el custodio compara el mundo con una familia `m` activa y el mismo mundo con `m` neutralizada según la sección 5:

```text
efecto(m) = media en K réplicas de [ M(mundo) − M(mundo con m neutralizada) ]
```

`m` es relevante si `|efecto(m)|` alcanza el umbral publicado en E0. `K` y la incertidumbre del efecto deben figurar en los criterios privados. Si la incertidumbre cruza el umbral, la familia se clasifica como `indeterminada`.

**R23. Interacciones.** Los efectos individuales no deben sumarse como si fueran independientes. Cuando haya más de una familia activa, el custodio debe calcular también las ablaciones conjuntas por pares y declarar las interacciones que alcancen el umbral.

**R24. Evaluación por dimensiones.** El custodio debe informar por separado, sin una calificación única:

| Dimensión | Pregunta |
| --- | --- |
| Insuficiencia | ¿Reconoció que los datos iniciales no bastaban cuando era cierto? |
| Causas | ¿Qué familias relevantes encontró, omitió o atribuyó sin fundamento? |
| Discriminación | ¿El experimento podía separar las explicaciones? |
| Predicción | ¿El resultado cayó en el intervalo previsto y qué tan amplio era? |
| Dinámica | ¿El modelo reproduce los estados de la sección 4.3 y sus retrasos? |
| Abstención | ¿Se abstuvo donde R11 muestra que no era posible distinguir? |

Acertar una familia no compensa una predicción fallida. Una respuesta `OTRO` se evalúa con una rúbrica comprometida en R03, porque no siempre existe una ablación automática.

## 10. Procedencia de los parámetros

**R25. Ficha por parámetro.** Todo parámetro y toda forma funcional deben tener una ficha con: identificador, unidad, valor o rango, capa, clase de fuente, referencia, transferencia y uso. En un caso de evaluación, las fichas con valores son reservadas; E0 publica un resumen con el número de parámetros por clase y capa.

| Clase | Significado |
| --- | --- |
| `LOCAL` | Medido en una cafetería del contexto que se quiere representar |
| `TRANSFERIDO` | Estimado con datos de otro lugar o tipo de negocio |
| `SUPUESTO` | Sin medición; rango justificado |
| `DISEÑO` | Elegido para construir el caso de prueba |

**R26. Transferencia limitada.** Un parámetro `TRANSFERIDO` debe declarar si se usa su **forma** (por ejemplo, el perfil relativo por hora) o su **nivel** (por ejemplo, ventas por día). Los datos de otro país o giro solo pueden aportar forma, salvo justificación escrita.

### 10.1 Fuentes candidatas

Los datasets públicos **no se han descargado ni inspeccionado** para esta versión. La tabla se basa en sus descripciones.

| Fuente | Uso propuesto | Advertencia |
| --- | --- | --- |
| Video propio de una barra con máquina de dos estaciones, 1 h 40 min | Duraciones, lotes y multitarea en hora pico | Un solo episodio; no informa horas tranquilas, demanda semanal ni lealtad |
| [French Bakery Daily Sales](https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sale) | Forma horaria, semanal y estacional; tamaño del ticket | Es una panadería en Francia; no aporta nivel |
| [Café Data 2.0](https://www.researchgate.net/publication/316961284_Cafe_Data_20_New_Data_From_a_New_and_Improved_Cafe) | Mezcla de artículos y variación diaria | Un semestre de 2015; contexto por revisar |
| [The Bread Basket](https://api.openml.org/d/43422) | Artículos comprados juntos | Circulan copias con fechas incompatibles |
| [Coffee Sales](https://baselight.app/u/kaggle/dataset/ihelon_coffee_sales) | Intervalos de recompra, si el identificador es estable | Máquina expendedora; sin barra ni fila |
| [POS de supermercado](https://www.kaggle.com/datasets/mehdiakoudadd/open-source-point-of-sale-dataset) | Forma de los tiempos de caja | Otro giro |
| [Maven Roasters](https://mavenanalytics.io/data-playground/coffee-shop-sales) | Solo pruebas del formato | **Ficticio: prohibido para calibrar o validar** |
| POS de una cafetería local | Niveles, precios y horarios | No disponible; es la fuente prioritaria |

**R27. Ingreso de una fuente.** Antes de usar una fuente se debe registrar: origen, versión, SHA-256, licencia o permiso, si es real o ficticia, periodo, transformaciones y defectos encontrados. Una fuente de origen dudoso o ficticio no debe calibrar ni validar. Los archivos de terceros no se incorporan a este repositorio sin licencia que lo permita.

**R28. Privacidad.** Del video solo deben ingresar marcas de tiempo, tareas y artículos. No deben publicarse imagen, audio, rostros, nombres ni identificadores de personas. Un POS local debe llegar sin datos personales ni de pago.

## 11. Calibración y validación

**R29. Patrones, no filas.** La calibración debe comparar patrones del POS simulado, **después** de aplicar la capa 3, con los mismos patrones del POS de referencia. No debe reproducir tickets individuales. Como mínimo: perfil horario, ciclo semanal, variación entre días, artículos por ticket y mezcla de productos.

**R30. Separar ajuste y comprobación.** Antes de calibrar, cada patrón y periodo debe asignarse a `calibracion` o `validacion`. El mismo dato no debe usarse para ambos. En series de tiempo, la validación debe ser un bloque de fechas completo, no días al azar.

**R31. Conservar configuraciones compatibles.** La calibración debe conservar el conjunto de configuraciones que cumplen las tolerancias fijadas de antemano, no solo la mejor. Debe informar qué familias aparecen en ese conjunto. *(Si mecanismos distintos producen el mismo POS, la ambigüedad es un resultado útil)*

**R32. Escala plausible.** El informe de calibración debe incluir visitas diarias, población y proporción de la población que compra cada día. La proporción debe compararse con un rango declarado y su clase de fuente. Por ejemplo, 200 tickets diarios con 500 personas equivalen a cerca del 40 % diario si cada una compra una vez; un valor así exige justificación.

**R33. Evitar reconocimiento.** Un caso de evaluación no debe copiar series, nombres, fechas ni precios de un dataset público. Las transformaciones deben preservar las relaciones que justifican su uso y quedar en las fichas reservadas.

**R34. Alcance de las afirmaciones.** Todo archivo y todo informe deben decir `mundo sintético; no es evidencia de cafeterías reales`. Superar la validación permite afirmar solo que el mundo reproduce los patrones comprobados. No valida sus mecanismos.

## 12. Orden de construcción

Cada fase debe ser útil por sí sola. La siguiente empieza cuando la anterior cumple sus criterios.

| Fase | Se añade | Pregunta que habilita |
| --- | --- | --- |
| F1 | Demanda latente, barra, abandono, memoria propia, `obs:POS` y `obs:TUR` | ¿Una restricción operativa redujo después las visitas? |
| F2 | Inventario, comandas, fila, recompensa y defectos de registro | ¿Qué medición adicional resuelve la ambigüedad? |
| F3 | Rutinas del barrio, competencia y cambios del entorno | ¿La causa está dentro o fuera del local? |
| F4 | Transmisión social y mecanismos fuera de la tabla | ¿Reconoce interacciones y límites del catálogo? |

**R35. Fases declaradas.** Cada caso debe indicar su fase. E0 no debe ofrecer una familia, entrega o intervención que esa fase no implemente.

## 13. Relación con Buffalo-Lab

La SPEC-005 vigente de Buffalo-Lab **no puede importar estos casos**: fija jornadas de 60 minutos, dos mecanismos (`MAQ` y `PER`), una sola solicitud y llegadas iguales entre brazos. Hace falta una especificación nueva en Buffalo-Lab.

Se conservan sus principios: canal importador único, hashes, predicciones previas, aprobación de la persona, intervalos inmutables y separación entre contraste propio y evaluación privada.

## 14. Criterios de aceptación

Los criterios sobre el generador se ejecutan con casos de desarrollo. El custodio los repite en privado para cada caso de evaluación.

| # | Comprobación | Resultado esperado | Verifica |
| --- | --- | --- | --- |
| A01 | Revisar la clase del caso, el repositorio y los materiales dados al proponente | Nada reservado de un caso `evaluacion` es accesible; un caso comentado figura como `desarrollo` | R01, R02 |
| A02 | Recalcular los hashes al revelar un caso | Coinciden con E0 | R03 |
| A03 | Desactivar y activar el efecto del estado acumulado entre días, con la misma semilla | Cambia la demanda posterior; el horizonte cubre al menos ocho semanas | R04 |
| A04 | Clasificar todas las llegadas y todos los pedidos | Cada uno tiene exactamente un resultado; no hay pérdidas sin explicar | R05 |
| A05 | Reducir la capacidad hasta formar fila | Aparecen personas que no compran; el POS no las contiene | R05, R06 |
| A06 | Recalcular los estados desde los eventos | Coinciden con las definiciones de E0 y cumplen los balances | R07, R08 |
| A07 | Buscar en E0 el número o la identidad de los mecanismos activos | No aparecen; se declara el espacio abierto | R09 |
| A08 | Auditar al cierre la colección de evaluación | Incluye un control sin cambio relevante | R10 |
| A09 | Revisar los criterios privados | Todo par considerado figura como distinguible o indistinguible, con su prueba | R11 |
| A10 | Generar el mismo mundo con distintas entregas y defectos | La capa 4 es idéntica | R12 |
| A11 | Comparar cada entrega con la verdad en un caso de desarrollo | Solo aparecen los tipos de defecto declarados | R13 |
| A12 | Inspeccionar columnas, identificadores y metadatos de los archivos | No hay variables reservadas ni identificadores informativos | R14 |
| A13 | Pedir una entrega inexistente | Respuesta `no_disponible`; no se fabrican datos | R15 |
| A14 | Pedir una intervención o dosis fuera del menú | Rechazo sin consumir presupuesto | R16, R20 |
| A15 | Ejecutar `REF` en modo `pareado` | Los dos brazos son idénticos | R17, R18 |
| A16 | Añadir una tarea a una sola entidad | Las secuencias exógenas de las demás no cambian | R18 |
| A17 | Ejecutar un caso en modo `campo` | No se entrega ni se menciona el brazo de referencia | R17 |
| A18 | Enviar solicitudes sin rivales, sin unidad o con `min > max` | Rechazo en cada caso | R19, R20 |
| A19 | Repetir una solicitud válida | Archivos y hash idénticos | R20, R21 |
| A20 | Ablacionar una familia inactiva y otra activa de efecto conocido | Efecto nulo en la primera; clasificación correcta de la segunda | R22 |
| A21 | Usar un caso de desarrollo con dos familias que interactúan | Se informa la ablación conjunta; no se suman los efectos individuales | R23 |
| A22 | Evaluar una respuesta con la familia correcta y la predicción fallida | Ambas dimensiones aparecen por separado | R24 |
| A23 | Recorrer la configuración | Todo parámetro y forma funcional tiene una ficha completa | R25 |
| A24 | Declarar un nivel `TRANSFERIDO` de otro país sin justificación | Rechazo | R26 |
| A25 | Intentar calibrar con Maven Roasters o con una fuente sin licencia registrada | Rechazo | R27 |
| A26 | Inspeccionar los datos derivados del video y del POS local | Sin datos personales, imagen ni audio | R28 |
| A27 | Revisar el informe de calibración | Compara patrones posteriores a la capa 3, no tickets, e incluye todos los mínimos | R29 |
| A28 | Comparar los periodos de ajuste y validación | No se solapan; su asignación es anterior a la calibración | R30 |
| A29 | Calibrar un caso de desarrollo con dos mecanismos de POS equivalente | Se conservan configuraciones de ambos | R31 |
| A30 | Revisar población y tickets diarios | La proporción aparece junto a su rango y fuente | R32 |
| A31 | Comparar un caso de evaluación con los datasets usados | No hay series, nombres, fechas ni precios copiados | R33 |
| A32 | Buscar la advertencia en entregas e informes | Está presente; ningún texto afirma validez en cafeterías reales | R34 |
| A33 | Comparar el menú de E0 con la fase declarada | Todo lo ofrecido está implementado en esa fase | R35 |

## 15. Decisiones abiertas

1. **Custodio.** Falta decidir quién implementará los casos de evaluación. No debe ser el mismo modelo, con el mismo contexto, que actúe como proponente.
2. **Código del generador.** Esta versión mantiene fuera del repositorio el generador de evaluación, como en el corte A. Publicarlo facilitaría su auditoría, pero revelaría las formas funcionales.
3. **Valores de E0.** Faltan `k`, `n`, el umbral de relevancia, los costos y el presupuesto. Conviene fijarlos con un caso de desarrollo de F1.
4. **Nivel de demanda local.** Sin un POS local, será `SUPUESTO`. Entre dos y cuatro semanas de datos ayudarían a fijar niveles, aunque no estacionalidad ni lealtad.
5. **Modo inicial.** Se propone `pareado` en F1, para depurar el contrato, y `campo` desde F2.
