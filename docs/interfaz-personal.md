# SDSC · Interfaz de personal para Buffalo

Contrato para el perfil de barrio. Una sesión por negocio. JSON, cabecera Authorization con Bearer y la clave del custodio. Fechas ISO locales, horas enteras, fin excluido, moneda MXN. Los ejemplos son ilustrativos. Usa siempre fechas posteriores a `hasta`.

## Consulta

- `GET /estado` devuelve `hasta`, `saldo` en puntos, `cupo` de avances, `tarifas`, `unidades`, tablas `autorizadas`, `prospectivas`, `agenda` y `personal`.
- `personal` contiene `acciones`, `salario_hora_mxn`, `turnos` y `nomina_extra`. Cada turno habitual tiene `codigo`, `puesto`, `inicio`, `fin` y `domingo` (true solo domingo, false lunes a sábado). El código identifica el turno. La nómina extra lista fecha e importe estimado en `mxn` por asistencia del refuerzo, con horas redondeadas al minuto. Una ausencia puede dejar la fecha sin fila. No equivale al cambio total del margen.
- `GET /datos/pos` devuelve líneas registradas. Contar folios distintos para tickets. Los demás registros se habilitan con `POST /medir/{tabla}` y se consultan con `GET /datos/{tabla}`. Consultar disponibilidad y costo en el estado. `POST /medir/entrevista` sin cuerpo habilita respuestas del encargado, falibles y limitadas a lo que recuerda.
- `POST /medir/observacion` cuesta 3 puntos por plan. Programar antes de avanzar. Ejemplo de dos fechas dentro de los próximos 12 días.

```json
{"dias":12,"desde":8,"hasta":11,"fechas":["2027-07-05","2027-07-06"]}
```

Sin fechas cubre todos los días del intervalo. El plan también sirve para muestra y banqueta. Solo se observa durante apertura, de 7 a 20 y domingos de 8 a 15. `GET /datos/observacion` entrega filas cada cinco minutos una vez transcurridos. Cada fila incluye fecha, hora, formados (grupos en espera), articulos_pendientes (artículos en cola de barra, no pedidos) y salidas (grupos que desisten antes de formarse o abandonan la fila en los cinco minutos siguientes). Son conteos manuales con omisiones y errores. No incluyen rechazos por mesa ni cancelaciones al pagar. No existe historial retroactivo.

## Experimento

`POST /experimento` avanza entre 1 y 28 días consecutivos desde el siguiente al corte. Consume un avance. La predicción es obligatoria y se conserva. Una acción por avance. Las fechas seleccionadas dentro del intervalo reciben el cambio y las demás continúan con la plantilla habitual. Ejemplo con días alternos.

```json
{"dias":12,"accion":"contratar","prediccion":"Bajará la fila media de 08 a 12 respecto de los días sin cambio","plan":{"fechas":["2027-07-05","2027-07-07","2027-07-09","2027-07-11","2027-07-13","2027-07-15"],"puesto":"caja","inicio":8,"fin":12}}
```

- `contratar` añade una persona en caja o barra. Se paga por horas trabajadas. Es el mismo refuerzo en la sesión, con aprendizaje por puesto y posibles ausencias.
- `mover_turno` añade al plan el campo `codigo` del turno a desplazar. Conserva su duración y cambia la hora inicial. Puede cambiar también el puesto. Por ejemplo, para un turno de seis horas, el nuevo intervalo puede ser de 12 a 18.
- `reasignar` también requiere `codigo`. Cambia de puesto dentro del turno, sin duplicar personal. Termina el servicio en curso antes de atender en el otro puesto.
- Ambos movimientos conservan horas programadas y no añaden recargo. Se requiere que otro turno del puesto de origen cubra todo el tramo retirado (para mover, todo el turno original). El turno debe aplicar a todas las fechas. No se permiten cambios simultáneos de plantilla.
- `observar` avanza sin intervención. Omitir `plan`.

Ejemplo de reasignación si el estado ofrece ese turno de barra con respaldo.

```json
{"dias":2,"accion":"reasignar","prediccion":"Menos fila y más artículos pendientes","plan":{"codigo":"T2","fechas":["2027-07-05"],"puesto":"caja","inicio":8,"fin":10}}
```

Respuesta exitosa de los POST: estado actualizado. HTTP 400 para solicitudes no permitidas, sin consumir el avance ni puntos. HTTP 401 para credenciales inválidas. Un resultado futuro incluye variabilidad. Los días sin intervención pueden conservar efectos de los anteriores.
