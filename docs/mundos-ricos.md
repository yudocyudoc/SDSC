# Cinco cafeterías enriquecidas, segunda generación

Se conservan los cinco `urbano-*` originales. `rico-reforma`, `rico-del-valle`, `rico-universitaria`, `rico-roma` y `rico-hospital` mantienen sus ubicaciones ficticias, semillas, clima histórico, calendarios, menú, población, pagos, registros imperfectos, turnos y aprendizaje. Cada una tiene 366 días de 2024, precedidos de 140 días de calentamiento. Los parámetros de operación y los cambios están en `casos/rico-*.json`; son material del constructor/evaluador, no del investigador.

## Mecanismos nuevos (no son recetas de Starbucks)

| Estructura | Implementación | Pregunta para Buffalo |
|---|---|---|
| Café preparado anticipadamente | Inventario de tazas por lote y vencimiento FIFO, máquina dedicada, tiempo de persona para preparar, gramos de café descontados al iniciar, taza/vaso, servicio pagado en caja, descarte y costo fijo diario | ¿La entrega rápida recupera clientes o sustituye bebidas? ¿Traslada la congestión a caja? ¿Paga la merma? |
| Comunicación de oferta | Antes de entrar o al pagar; únicamente candidatos a espresso/americano; un producto por pedido; si no queda café se conserva el pedido convencional | ¿Anunciarlo antes de decidir hacer fila cambia la pérdida en puerta? |
| Orientación anticipada | Personal de caja/barra disponible ocupa tiempo orientando a alguien que espera; si termina antes del cobro puede reducirlo. No crea un trabajador gratuito ni altera el orden de caja | ¿Conviene reservar una persona o aprovechar capacidad flexible? |
| Trabajo de soporte y administración | Cuatro acumuladores de segundos pendientes (limpieza, reposición, administración, mantenimiento), entradas diarias, ventanas de ejecución y bloques no interrumpibles; se asigna al mismo equipo que cobra y prepara | ¿Qué capacidad parece ociosa pero se emplea en otras obligaciones? ¿Cuándo proteger trabajo de soporte desplaza la fila? |
| Justicia/experiencia | Comparaciones visibles hipotéticas entre clientes presenciales: un pedido pagado después se entrega antes; posible penalización acotada de espera percibida y efecto en la memoria. La orientación puede reducir espera percibida sin cambiar el reloj | ¿La espera recordada tiene algo que ver con el orden observado y el reconocimiento, además de la demora física? |

El registro de la venta y la comanda continúan siendo instrumentos administrativos imperfectos; ni una comanda cerrada ni su hora sustituyen una entrega real. Los pedidos remotos no compran café filtrado en esta primera versión. La cafetera de lote es un equipo único distinto de la estación espresso, y sólo se puede elaborar un lote simultáneo. La reposición ocurre cuando baja el stock según el umbral configurado y hay un barista libre, no a partir de demanda futura conocida. Los granos descartados se reclasifican de consumo a merma sin restarlos dos veces del inventario. La información en puerta modifica solamente la estimación de espera antes de formarse; no se inventan peatones adicionales ni se garantiza una taza al cliente que entra.

Las tareas auxiliares se hacen cuando queda personal libre tras el trabajo principal (`ocio`) o se priorizan al liberarse una persona después de la hora de protección (`protegida`). No desplazan un trabajo ya iniciado. La deuda no se borra al cerrar y no supone todavía fallos de máquina ni deterioro de higiene. La limpieza de una mesa del módulo original sigue siendo otra magnitud (disponibilidad de mesa); no se ha integrado todavía en un agente específico. La métrica de justicia es un proxy, no una medición de emociones o satisfacción; no todos los adelantamientos son injustos. No se modela aún enojo independiente, queja, entrenamiento de hospitalidad, equipo compartido con lote ni mayor fidelidad por calidad de bebida.

## Contextos y trayectorias

- **Reforma:** flujo de oficina, café de entrega rápida y soporte protegido; cambia el momento de anunciar la oferta y vuelve posteriormente a la anterior.
- **Del Valle:** flujo vecinal y salón, comienza sin café del día y luego lo ofrece en caja; orientación asignada a caja que no consigue tiempo con su política actual.
- **Universitaria:** precio y horarios escolares, sustitución débil; prueba publicitar en entrada, modifica tamaño/horario de lote e incorpora orientación.
- **Roma:** mesas y demanda de estancia, sin producto de lote; crece la carga de soporte y el mantenimiento acumula trabajo por una ventana muy estrecha. Después se amplía la ventana, no se borra la deuda.
- **Hospital:** tiempo escaso y oferta anticipada; modifica tamaño y duración de lote, y protección de tareas.

Las fechas se describen en las configuraciones, no en los registros operativos públicos. Las cinco semillas no son un examen ciego ni cinco tiendas reales. No se seleccionaron los parámetros para que una política de Buffalo gane.

## Antecedentes y parámetros

Se incorporan mecanismos recogidos en la investigación profunda de Starbucks del 29-dic-2026 (apartados de trabajo, colas, filtrado y experiencia), no sus estimaciones corporativas. Referencias primarias y académicas recogidas en esa investigación:

- [Lu et al. (2013), efectos de la cola sobre compras y sustitución](https://repositorio.uchile.cl/bitstream/handle/2250/126320/Measuring%20the%20Effect.pdf?sequence=1): la sustitución puede ser baja. No se traslada el 7% del supermercado al café.
- [Proyecto University of Washington, asignación de recursos](https://ise.washington.edu/files/students/seniorprojects/17starbuckssm.pdf): separación de posiciones y recursos compartidos.
- [Zhou y Soman, percepción de justicia en filas](https://doi.org/10.1002/mar.20208): comparación y orden de servicio.
- [Estudio de espera y comportamiento posterior en restauración](https://doi.org/10.1016/j.jom.2018.05.001): demora, abandono y retorno, estructura previamente incorporada en memoria/hábito.
- [Polivalencia frente a especialización](https://doi.org/10.1111/j.1937-5956.2005.tb00020.x): la capacidad flexible no es universalmente mejor.

La evidencia no identifica probabilidades de elegir café preparado, minutos que ahorra una orientación, penalización percibida ni descomposición representativa de jornada en México. Son parámetros hipotéticos diferentes por zona. También lo son los costos, tamaño/duración de lote, y las ventanas de trabajo. Las 30–45 min de conservación de estos casos son supuestos simulados, **no instrucciones sanitarias**. Los tiempos de administración tampoco equivalen a observación de un barista real. Se mantiene la distinción de evidencia del documento [mundos urbanos](mundos-urbanos.md).

## Ejecutar

Desde la raíz del repositorio:

```sh
python -m pip install -r requirements.txt
python -m sdsc.generar_ricos --workers 4
python -m unittest discover -s tests
python -m sdsc.api
```

El generador produce `datos/rico-*/` y `verdad/rico-*/` por separado. Conserva el menú cobrado en POS, precios vigentes, comandas, turnos y contexto; `operacion.csv` sólo en verdad contiene totales de tazas, tiempos y deuda. `visitas.csv.gz` distingue espera física de percibida. El resumen privado comprueba balance de insumos, tazas, deuda y resultados completos, y se guarda en `verdad/ricos-resumen.json`. No se versionan los CSV de cada corrida.

El API admite cambios parciales de política por fecha, por ejemplo:

```json
{"caso":"rico-reforma","hasta":"2024-12-31","cambio":{"tipo":"operacion","desde":"2024-06-01","lote":{"anuncio":"puerta","tazas":3}}}
```

El API general no es una frontera de seguridad contra un agente con acceso al repo. Para un examen ciego se debe aislar el acceso a casos, verdad, resumen y código. No hay aún una tabla pública de observación específica de tareas, orientación o justicia; se requeriría muestreo de campo independiente. No entregar la verdad como medición. Estos escenarios se generan con el motor de eventos de SDSC, no con el investigador OpenModelica; no se introduce nueva biblioteca ni se modifica buffalo-modelico.
