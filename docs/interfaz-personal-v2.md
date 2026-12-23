# SDSC · Contrato público de personal v2 para Buffalo

Este documento basta para preparar el adaptador. El primer ensayo de contratación conserva la [v1](interfaz-personal.md). V2 requiere una sesión nueva que ofrezca `personal.version = 2`. No se migra una sesión en curso. La versión queda fija. No habilitar aprendizaje o rotación durante una medición v1.

## Transporte y estado

Servicio JSON de un solo negocio. Cabecera `Authorization: Bearer <clave>`. Fechas locales ISO, lunes a sábado 07–20 y domingo 08–15. Intervalos en horas enteras, fin excluido. Importes MXN. Usar el corte devuelto por el servidor. Los ejemplos corresponden a un corte ficticio del 4 de julio de 2027.

- `GET /estado` devuelve hasta, saldo en puntos, cupo de avances, agenda, prospectivas, autorizadas, tarifas, unidades y personal. Sin versión explícita tratar como v1.
- `personal` ofrece acciones, salario_hora_mxn, nomina_extra (fecha y mxn aproximados por asistencia del refuerzo), turnos, tareas, candidatos y negocio.
- Un turno contiene codigo, puesto (caja o barra), inicio, fin, domingo y plaza. Domingo false significa lunes a sábado. El código selecciona un turno. La plaza agrupa los turnos del mismo titular. Un relevo afecta a todos los turnos de la plaza. No inferir identidad a partir del código después de un relevo.
- `personal.negocio` contiene declaraciones del dueño. Los campos son pregunta, inicio_pico y fin_pico en horas, horas_minimas_turno, costo_turno (cotización diaria), costo_observar_dia, margen_ticket (intervalo en pesos después de insumos), espera_extra_aceptable (minutos) y dias_en_juego. Un campo desconocido es null. La cotización puede diferir de la nómina observada. No deducir margen a partir de ventas.
- `POST /medir/<tabla>` habilita una fuente. Sin cuerpo para registros y declaraciones. `GET /datos/<tabla>` entrega una lista de filas autorizadas. Las fuentes prospectivas requieren un plan previo y un avance. Los POST exitosos devuelven el estado. HTTP 400 indica solicitud rechazada sin cobro ni avance, 401 indica credenciales inválidas. No reenviar un experimento tras perder conexión sin verificar el corte.

## Registros y preguntas

| Fuente | Puntos | Qué se obtiene |
|---|---:|---|
| pos | 0 | Líneas de artículos, fecha, hora, ticket_id opaco, articulo, cantidad, precio_unitario y pago. Puede faltar registro. |
| sensor | 2 | Entradas de personas por 5 minutos. Sin pedidos remotos. |
| entrevista | 0 | Pregunta, respuesta y calidad. Buscar pregunta igual a cabe_otra_en_barra. Si no se sabe, devolver «no sé». |
| declaraciones | 0 | codigo de plaza, antiguedad y experiencia declaradas del titular actual. |
| competencias | 1 | Foto vigente por codigo, tarea, nivel y revision. 0 sin práctica, 1 con guía, 2 supervisión, 3 autonomía, 4 enseña. Ausente o null significa sin evaluar. |
| movimientos_personal | 1 | fecha, codigo y evento alta o baja desde el inicio del historial. |
| capacitacion | 1 | fecha, tutor, aprendiz, tarea, minutos previstos y realizada. |
| incidencias | 1 | Solo si existe registro. fecha, tarea, observadas y correcciones. No atribuir una incidencia a una persona. |

La disponibilidad efectiva y las tarifas se consultan en el estado. Los registros se habilitan una vez. Guardar con fecha las fotos vigentes antes de sustituir. La entrevista y las competencias no certifican productividad.

## Observación

Programar `POST /medir/pico` (3 puntos por plan) o `POST /medir/cronometro` (2). Ejemplo de plan para días seleccionados dentro de los próximos 12 días. Omitir fechas para todos. Un plan cubre de 1 a 28 días y no puede solaparse con otro de la misma fuente. Los puntos limitan acceso y no representan pesos.

```json
{"dias":12,"desde":8,"hasta":11,"fechas":["2027-07-05","2027-07-06"]}
```

- `pico` devuelve fecha, hora, formados (grupos esperando antes de pagar), pendientes (tickets distintos con artículos en cola de barra, excluye los que solo están en preparación), se_van (grupos que abandonaron la fila en los cinco minutos siguientes) y miran (null). Son estimaciones manuales imperfectas. Promediar las dos fotos y sumar abandonos por día dentro del pico. No sumar observaciones solapadas. La tabla v1 observacion cuenta artículos y mezcla motivos de salida.
- `cronometro` entrega fecha, hora de inicio, actividad (cobro o preparacion), minutos y unidades. Solo se muestrean tareas completas dentro del horario. Cobro es un intento presencial por grupo, incluso si falla. Preparación es un lote de uno o más artículos. No son minutos por cliente. No hay mínimo garantizado de muestras. El tamaño del lote afecta al tiempo.
- Un registro ausente no equivale a cero. Una observación nueva no reconstruye el pasado.

## Prueba

`POST /experimento` avanza de 1 a 28 días naturales desde el día posterior al corte. Requiere prediccion no vacía, dias y accion. Salvo observar, las acciones de personal requieren plan. Una acción por avance. Las fechas han de estar dentro del avance. Programar primero todas las observaciones necesarias.

```json
{"accion":"contratar","dias":4,"prediccion":"Bajará la fila de caja","plan":{"fechas":["2027-07-06","2027-07-08"],"puesto":"caja","inicio":8,"fin":12}}
```

- observar omite plan. Para alternar, indicar solo las fechas con intervención. Los días restantes pueden conservar efectos de jornadas anteriores.
- contratar añade el mismo refuerzo con aprendizaje y asistencia variable. mover_turno añade codigo y conserva la duración del turno, desplazando su inicio. reasignar añade codigo y cambia de puesto dentro del turno. En ambos casos otro turno debe cubrir el tramo retirado. Si no cabe la distribución propuesta, informar que no es viable. Nunca redondear una intervención de 15 minutos a una hora sin acordarlo.
- capacitar reserva una sesión pagada en la primera coincidencia disponible. Una sesión por persona y día, de 1 a 60 minutos. Verificar su realización en capacitacion. Usar códigos de turnos distintos con coincidencia en esa fecha y una tarea de personal.tareas.
- sustituir cambia de manera persistente al titular desde la fecha indicada. Solo se permite un candidato disponible en personal.candidatos, con codigo y experiencia declarada. El reemplazo conserva los horarios de la plaza. No se heredan competencias. No hay marcha atrás dentro de la sesión ni estimación automática de costos de salida o selección. Es un escenario sintético, nunca una orden de baja laboral.

Ejemplos independientes para sesiones v2 con esos turnos y candidatos disponibles.

```json
{"accion":"capacitar","dias":7,"prediccion":"La fila crecerá durante la práctica","plan":{"fecha":"2027-07-05","tutor":"T1","aprendiz":"T2","tarea":"leche","minutos":20}}
```

```json
{"accion":"sustituir","dias":14,"prediccion":"Aumentará la espera inicial","plan":{"fecha":"2027-07-05","codigo":"T2","candidato":"C0"}}
```

## Adaptación al contrato de Buffalo del PR 28

1. Construir bloques de 15 minutos con los turnos programados y el pico declarado. Separar domingos. Un día completo abarca 52 bloques o 28 el domingo. Si el motor requiere 32, fijar una ventana comparable de 8 horas antes de investigar y conservar los tickets de fuera para evaluar el día completo. Si se desplaza trabajo fuera de la ventana, ampliar el modelo o declarar la limitación.
2. Contar folios distintos por hora registrada. El POS no certifica que se observaron todos los cobros. Excluir días con fallas documentadas y declarar cobertura. Sumar cantidad por folio da artículos por ticket. Confirmar si Buffalo llama pedido a un artículo antes de alimentar pedidos. Si la unidad difiere, dejar la entrada sin resolver.
3. Usar pico para contar_fila y contar_salidas. Si se usa una sola observación para ambas, cobrar el plan una vez. Un día con miran desconocido conserva null. Para cronometrar acordar la unidad antes de combinar lotes o comparar con el motor.
4. Traducir mover_a_* a reasignar, horario_* a mover_turno y contratar_* a contratar solo si se reproduce la plantilla propuesta. Registrar las fechas con intervención y sin ella. No confundir admisión del plan con asistencia efectiva.
5. Guardar predicción y huella antes de avanzar. Registrar por separado costos monetarios, puntos y días. Mantener las cinco salidas de Buffalo, incluida sin_modelo. Si faltan datos indispensables, informar falta_evidencia.
