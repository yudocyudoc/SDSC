# SDSC · Contrato de prueba

## Motor

El rechazo sin mesa registra cero minutos transcurridos, pero no suministra una observación de servicio. Sigue penalizando el hábito. La actualización personal y el boca a boca excluyen ese evento, incluso durante los 140 días previos al historial. Un vínculo sí puede recibir información de otra visita válida.

La configuración interna admite mecanismos booleanos. Por defecto están activos. Durante el calentamiento todos funcionan para partir del mismo estado. Al comenzar el historial se aplican los interruptores.

| Nombre | Efecto de desactivar |
|---|---|
| espera | Se congela el aprendizaje de la experiencia propia. Los vínculos pueden seguir influyendo. |
| boca | Se interrumpe la transmisión social. Para congelar toda la memoria desactivar también espera. |
| habito | Se congela el hábito, incluido su olvido diario. |
| refuerzo | No se aplica el apoyo al día siguiente, tampoco el heredado del calentamiento. |

Las diferencias miden la consecuencia de congelar una actualización a partir del día cero. No equivalen a eliminar toda su historia o a identificarla con datos observados. Los cambios de tipo local con demora_caja y fechas inclusivas permiten choques temporales. Los casos públicos siguen siendo demostraciones.

## Acceso del investigador

El custodio crea una sola Sesion por base privada, con un proceso exclusivo. El motor recibe exclusivamente la configuración interna. La clave HTTP aleatoria de al menos 32 caracteres se envía mediante Authorization con esquema Bearer. El servidor escucha en loopback. Usar un canal privado autenticado si se conecta desde otra máquina. No exponer la API de desarrollo, el repositorio, la base, la consola ni el sistema de archivos al investigador. Esta fachada no aísla procesos que comparten permisos de lectura.

| Operación | Resultado |
|---|---|
| GET /estado | Fecha de corte, presupuesto, cupo y tablas disponibles |
| GET /datos/pos | Ventas por línea y folios opacos persistentes |
| POST /medir/contexto | Habilita contexto por 1 punto |
| POST /medir/sensor | Habilita sensor por 2 puntos |
| POST /medir/salon | Habilita salón por 4 puntos |
| POST /medir/comandas | Habilita comandas por 2 puntos |
| GET /datos/{tabla} | Historial autorizado, sin consultas de otros casos |
| POST /experimento | Avanza de 1 a 28 días desde el día siguiente al último observado |

Se inicia con seis puntos y dos avances. Las mediciones se habilitan una sola vez por sesión y cubren también los nuevos días. Se excluyen costos, conteos clasificados, turnos, identidad de trabajadores y códigos secuenciales. La medición de salón todavía supone observación perfecta.

Ejemplo de avance

```json
{"dias":14,"accion":"caja_rapida","prediccion":"Disminuirá la fila media de apertura"}
```

Se puede elegir observar, caja_rapida (factor 0.7), estacion_extra (+1) o descuento (10 %). Cada acción vence al terminar su periodo. No se admiten fechas ni semillas del cliente. Un avance consume cupo incluso si solo se observa. Se sortean innovaciones por día futuro, manteniendo la población y el pasado. No hay ramas alternativas ni retroceso. SQLite conserva la trayectoria, decisiones y presupuesto. Proteger también las copias de seguridad. Los costos son supuestos de diseño, no pesos mexicanos.
