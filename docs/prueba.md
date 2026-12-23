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

Se inicia con seis puntos y dos avances. Los archivos preexistentes se habilitan una vez y cubren los nuevos días. Se supone que el sensor de entrada y las reservas de salón ya se registraban. En Barrio también hay terminal histórica por dos puntos y entrevista sin costo. Se excluyen costos, conteos clasificados, turnos, identidad de trabajadores y códigos secuenciales. La medición de salón todavía supone observación perfecta.

Ejemplo de avance

```json
{"dias":14,"accion":"caja_rapida","prediccion":"Disminuirá la fila media de apertura"}
```

Se puede elegir observar, caja_rapida (factor 0.7), estacion_extra (+1) o descuento (10 %). Cada acción vence al terminar su periodo. No se admiten fechas ni semillas del cliente. Un avance consume cupo incluso si solo se observa. Se sortean innovaciones por día futuro, manteniendo la población y el pasado. No hay ramas alternativas ni retroceso. SQLite conserva la trayectoria, decisiones y presupuesto. Proteger también las copias de seguridad. Los costos son supuestos de diseño, no pesos mexicanos.

## Trabajo de campo

En Barrio, GET /estado indica las fuentes prospectivas y la agenda. POST /medir/banqueta (dos puntos por plan) o POST /medir/muestra (tres) requiere un cuerpo JSON. Por ejemplo, para siete días consecutivos de mediodía a dos de la tarde:

```json
{"dias":7,"desde":12,"hasta":14}
```

Empieza mañana respecto al cierre actual. Se aceptan entre 1 y 28 días naturales y horas enteras de 7 a 20, inicio incluido y fin excluido. Sólo se observa mientras esté abierto. Los domingos abre de 8 a 15. No se cobran solicitudes inválidas, ventanas totalmente cerradas, solapamientos en una misma fuente ni duplicados exactos. Un duplicado devuelve el estado sin modificarlo. La tarifa fija por plan no mide horas de trabajo.

La reserva no avanza el reloj. La primera consulta GET /datos/muestra devuelve una lista vacía hasta que se ejecute POST /experimento con un avance, por ejemplo:

```json
{"dias":7,"accion":"observar","prediccion":"La proporción de grupos que pagan será mayor al mediodía"}
```

Un avance parcial entrega sólo lo transcurrido. La ventana termina aunque se siga avanzando. En la muestra se sigue a los grupos que llegaron dentro de la ventana hasta su desenlace. Varias franjas disjuntas pueden cubrir el mismo periodo si hay saldo. La agenda persiste al reiniciar. Las bases antiguas de Barrio sin agenda deben conservarse aparte y comenzar una sesión nueva. Los CSV locales del evaluador no son una fuente accesible para el investigador.
