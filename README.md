# SDSC

Registros continuos y sintéticos de una cafetería: operación y comportamiento de sus clientes. Sirve para probar investigaciones de dinámica de sistemas cuando no hay datos reales con suficiente detalle.

El primer caso cubre 26 semanas, del 4 de enero al 4 de julio de 2027, y ya está en `datos/caso-01/`.

## Consultar los datos

Hace falta Python 3.10 o posterior. En PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m sdsc.api
```

En otra ventana:

```powershell
$api = "http://127.0.0.1:8000"

# qué hay disponible
Invoke-RestMethod "$api/casos"

# inventario de leche de los primeros diez días de marzo
(Invoke-RestMethod "$api/datos/caso-01/inventario?insumo=leche&desde=2027-03-01&hasta=2027-03-10").filas
```

Tablas: `pos`, `comandas`, `sensor`, `inventario`, `turnos`, `precios`, `resenas` y `contexto`. Cualquier columna sirve de filtro. `limite` (10,000 si se omite) y `salto` sirven para paginar; `total` dice cuántas filas cumplen el filtro. También se pueden leer los CSV directamente.

## Probar un cambio

```powershell
$cuerpo = @{
  caso = "caso-01"; hasta = "2027-08-01"
  cambio = @{ tipo = "precio"; desde = "2027-07-05"; factor = 0.9 }
  prediccion = "suben los tickets"
} | ConvertTo-Json -Depth 5
$exp = Invoke-RestMethod "$api/experimentos" -Method Post -Body ([Text.Encoding]::UTF8.GetBytes($cuerpo))

(Invoke-RestMethod "$api/datos/caso-01/pos?experimento=$($exp.id)&desde=2027-07-05").total
```

Sin `cambio`, el mundo continúa igual: es el grupo de comparación. La predicción es opcional y se guarda junto con el experimento en `experimentos/`.

| `tipo` | Campos |
| --- | --- |
| `precio` | `factor`, `articulos` (opcional) |
| `plantilla` | `quitar`: lista de personas; `agregar`: lista de `{persona, puesto, inicio, fin, ritmo}`. `puesto` es `caja` o `barra`; un `ritmo` mayor que 1 es más lento |
| `estaciones` | `numero` de estaciones de espresso |

Todos llevan `desde` y aceptan `hasta`.

## Generar otro caso

Copia `casos/caso-01.json`, cambia `id`, `semilla` o `cambios`, y ejecuta:

```powershell
python -m sdsc.generar casos/caso-02.json
python -m unittest discover -s tests
```

Además de los tres tipos anteriores, un caso acepta cambios que el negocio no controla: `competencia`, `oficinas`, `proveedor`, `calidad` y `registro`. La seguridad de la API es mínima: solo escucha en el propio equipo.

## Carpetas

| Ruta | Contenido |
| --- | --- |
| `datos/` | Lo que la cafetería registró |
| `verdad/` | Lo que realmente pasó; **no se le pasa a quien investiga** |
| `casos/` | Configuración y cambios introducidos; **tampoco** |
| `sdsc/` | Simulador, registros y API |
| `docs/specs/` | [SPEC-001](docs/specs/SPEC-001-mundo-barrio-cafeteria.md) |

Los parámetros son supuestos y todavía no se han ajustado con datos reales.

## Laboratorio de cafetería con salón y delivery

Ejecutar desde la raíz. Los casos 02 y 03 se generan localmente. No hacen falta servicios ni llamadas a modelos.

```powershell
python -m sdsc.generar casos/caso-02.json casos/caso-03.json
python -m sdsc.inferencia datos/caso-01
python -m sdsc.inferencia datos/caso-02
python -m sdsc.inferencia datos/caso-03
python -m sdsc.laboratorio datos/caso-02 --presupuesto 40
python -m sdsc.comparar
python -m unittest discover -s tests
```

El caso 02 añade congestión, grupos, mesas, refuerzos y costos. El 03 activa delivery a partir del 5 de abril con la misma semilla. En la API se puede pasar un cambio como `{"tipo":"local","desde":"2027-04-05","delivery":0.2}` sobre el caso 02. También admite mesas (lista de capacidades), limpieza, demora_caja, adaptar y umbral_fila. Los cambios de asignación decididos hoy se materializan mañana. Generar antes de arrancar la API y reiniciarla al cambiar los CSV.

[Diseño, parámetros, pruebas y límites](docs/laboratorio.md) · [Resultados pareados del evaluador](docs/pares.json)

Para una prueba ciega entregar únicamente los CSV autorizados. El repositorio, la API sin restricciones, los informes del evaluador, los escenarios y verdad/ revelan información del diseño.

## México · perfil CDMX v1

Dos configuraciones opcionales conservan intactos los casos anteriores. Los insumos locales, transferencias y supuestos están separados en [Calibración parcial](docs/mexico.md).

```powershell
python -m sdsc.generar casos/cdmx-01.json casos/cdmx-02.json
python -m sdsc.diagnostico_mx
python -m sdsc.comparar --control casos/cdmx-01.json
python -m sdsc.carga_mx
```

Los tres análisis finales son para el evaluador. No compartir los resultados con el investigador ciego.

## Evaluación restringida

Ver [contrato de prueba](docs/prueba.md). La API general es para desarrollo y contiene información privilegiada. Para ensayos ciegos usar únicamente la fachada de un caso en un proceso del custodio externo al entorno de investigación.

Los resultados de salón y delivery se regeneraron tras corregir la memoria de los grupos rechazados por falta de mesa. Regenerar los CSV anteriores y arrancar una sesión nueva. No combinar experimentos guardados por versiones distintas.

## Cafetería de barrio

[Investigación, datos de referencia y límites](docs/barrio.md) del perfil opcional de siete mesas. Separa tránsito, grupos, compras y registros. Compara mediciones por horario y calcula costos físicos. Los ejemplos son de desarrollo público.

[Pagos y conciliación](docs/pagos.md) incluye el perfil opcional barrio-pagos y cinco escenarios reproducibles.

[Entre mesas](visor/README.md) permite reproducir cinco jornadas desde el navegador con el HTML autónomo del visor.

## Cinco mundos urbanos CDMX

[Datos externos, mecanismos, generación y límites](docs/mundos-urbanos.md).
En la rama de desarrollo urbano, ejecutar `python -m sdsc.generar_urbanos` desde la raíz para materializar cinco historias de 2024, con sus registros y verdad separados.
`python -m sdsc.plantillas_urbanas` reproduce el primer contraste de plantilla. `GET /ubicacion/{caso}` devuelve el contexto de los casos que lo registran.

### Cafeterías urbanas enriquecidas

Cinco nuevas historias (`rico-*`) con café de lote, orientación, tareas secundarias y experiencia percibida, sin reemplazar los mundos originales. [Mecanismos, límites y generación](docs/mundos-ricos.md). El [resumen del evaluador](docs/ricos-resultados.json) contiene resultados, no debe proporcionarse al investigador en una prueba ciega.

### Cafeterías con vida propia

Cinco casos `vivo-*`: días buenos y malos, ráfagas, equipo que descansa y se enferma, máquinas que fallan y clientes que se mudan. Incluye semillas por capa. [Mecanismos, medición contra dos negocios reales y límites](docs/variacion.md).

### Variantes de clientela (investigación de correspondencia)

[Auditoría de evidencia y escenarios](docs/clientela-evidencia.md): parámetros
opcionales que conservan la referencia histórica; generación privada de familias
con `python -m sdsc.generar_clientela --semilla 1234 --salida /tmp/clientela`.
No son cafeterías calibradas a datos locales. Las configuraciones no se entregan
al modelo investigador.

### Llegadas y grupos

[Auditoría empírica y configuraciones](docs/llegadas-evidencia.md):
alternativa de tamaños de grupo observada en Portland por tipo de día;
perfiles de concentración y ráfagas, con valores históricos compatibles.
`python -m sdsc.generar_llegadas --semilla 1234 --salida /tmp/llegadas`
genera configuraciones privadas; admite cruce con perfiles de clientela.

### Servicio y capacidad productiva

[Auditoría de tiempos, secuenciación, capacidad y evidencia](docs/servicio-evidencia.md):
ley de caja observada en Santa Fe como alternativa, sensibilidad de barra y
habilidades por tarea, contraste de actividades secundarias. La traza
`servicio_real.csv` es privada del evaluador. Generación reproducible con
`python -m sdsc.generar_servicio --semilla 1234 --salida /tmp/servicio`.

### Mantenimiento y condición operativa

[Antecedentes, acumuladores y escenarios](docs/deterioro-evidencia.md):
índice reversible de condición ligado a extracciones y mantenimiento
realizado, hipótesis separadas de velocidad y calidad, balance y
traza privada. `python -m sdsc.generar_deterioro --semilla 1234 --salida /tmp/deterioro`
genera familias privadas cruzables con las tres fases anteriores.

### Abastecimiento y caducidad

[Auditoría, hipótesis y contrato de API](docs/abasto-evidencia.md).
Mundos opcionales con posición de inventario, vida residual por lote y
políticas de compra; `python -m sdsc.generar_abasto --semilla 1234 --salida /tmp/abasto`.
API local: `GET /capacidades/{caso}`, tabla `pedidos_insumos` y cambio
`abasto`. Custodio: fuentes autorizables e intervención futura de abasto
solo para casos habilitados. No exponen las trazas privadas.

### Surtido, sustitución y retorno

[Fase 6: antecedentes, escenarios, resultados y API](docs/surtido-evidencia.md).
Mecanismo opcional de elección y desconfianza en la disponibilidad,
separado de calidad y espera. Generador:
`python -m sdsc.generar_surtido --semilla 1234 --salida /tmp/surtido`.
Observación pública `muestra_surtido` (prospectiva en custodio) y
política `surtido` para habilitar ofertas. Las trazas individuales y
la memoria verdadera permanecen privadas.
