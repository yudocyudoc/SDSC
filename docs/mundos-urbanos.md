# Cinco cafeterías ficticias, entornos urbanos reales · primera generación

Base: rama `feat/aprendizaje-rotacion`, commit `aa9beffa8396a6fa149d13ff122380e43bb5b190`. Se conservan local, barrio, pagos, aprendizaje, turnos y API general. No se usan los modelos de Buffalo para generar datos. Los formatos de los casos anteriores no cambian.

## Reproducir

Desde la raíz, con NumPy instalado (prueba de referencia: Python 3.12 y NumPy 2.3.5):

```sh
python -m pip install -r requirements-urbano.txt
python -m sdsc.generar_urbanos
python -m unittest discover -s tests
python -m sdsc.api
```

Se generan 366 días (2024 bisiesto) tras 140 días de calentamiento. Las cinco carpetas `datos/urbano-*` y sus correspondientes `verdad/urbano-*` son salidas locales reproducibles, no se versionan los CSV voluminosos. El resumen privado incluye SHA-256 de cada archivo. `GET /ubicacion/urbano-reforma` devuelve únicamente contexto público. El acceso a fuentes para un examen ciego debe delimitarse fuera de la API general; no entregar configuraciones ni verdad. La API restringida heredada no expone todavía este nuevo endpoint.

| Caso | CP | Tipo de entorno (hipótesis) | Contexto |
|---|---|---|---|
| urbano-reforma | 06600 | Oficinas | Juárez, Cuauhtémoc |
| urbano-del-valle | 03100 | Residencial mixto | Del Valle Centro, Benito Juárez |
| urbano-universitaria | 04510 | Universidad | Ciudad Universitaria, Coyoacán |
| urbano-roma | 06700 | Comercio y ocio | Roma Norte, Cuauhtémoc |
| urbano-hospital | 06720 | Hospitalario | Doctores, Cuauhtémoc |

Son **cafeterías inventadas**, no observaciones de negocios existentes. Las coordenadas son puntos aproximados de referencia, no domicilios comerciales. El CP etiqueta el entorno; no mide su población. La cartografía, capturada en 2026, no es una reconstrucción histórica de 2024.

## Qué es observado y qué es supuesto

- **Clima:** 884 valores diarios por zona de Open-Meteo, del 1-ago-2023 al 31-dic-2025, máxima y precipitación. Selección automática del modelo del archivo histórico, no medición de una estación en la cafetería. El URL exacto, coordenadas solicitadas/devueltas y unidades se congelan en `contexto/*.json`. Tres puntos comparten una celda de malla y dos otra; no se finge resolución meteorológica a nivel calle. El horizonte excedente se rechaza explícitamente. La lluvia realmente modifica la demanda; la relación lluvia-demanda es hipotética. La temperatura se informa, pero todavía no modifica el comportamiento.
- **Geografía:** conteos de objetos etiquetados extraídos del [API de OpenStreetMap](https://wiki.openstreetmap.org/wiki/API_v0.6#Retrieving_map_data_by_bounding_box), en rectángulos de ±0.003 grados (aprox. 600×660 m). [© OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright). La cobertura y duplicación nodo/polígono son desconocidas. Cero etiquetas no significa cero negocios. La cartografía no se convierte automáticamente en flujo ni en competencia. La extracción original se identifica por huella y URL; los conteos congelados se usan como contexto descriptivo. `python herramientas/contexto_osm.py --descargar` permite actualizar los conteos explícitamente (no durante la simulación).
- **CP:** [SEPOMEX](https://www.correosdemexico.gob.mx/SSLServicios/ConsultaCP/Descarga.aspx), [directorio UNAM](https://directorio.unam.mx/), [referencia del Hospital General](https://www.obras.unam.mx/pagina/docs/planta_fisica_doc/A__Estad%C3%ADstica_ZMVM_2026.pdf). No se importó la base censal ni DENUE; falta obtener sus datos de forma utilizable. Tampoco se ha estimado el tránsito real.
- **Comportamiento:** mezclas de cuatro segmentos, horas, paciencia, respuesta al precio y la lluvia, vacaciones, memoria y hábito, tamaño, menú, oferta, alquiler, salario, incidentes e intervenciones: hipótesis de escenarios. Se conservan los antecedentes de [perfil CDMX](mexico.md), [barrio](barrio.md), [pagos](pagos.md) y [aprendizaje](aprendizaje.md). La forma de las curvas no se vende como calibración local. Salarios incluyen supuesta carga patronal; no representan salario legal ni oferta laboral validada. Fechas de vacaciones y apertura festiva son supuestos operativos, no calendario oficial escolar ni laboral.

## Semillas de investigación

| Pregunta | Representación actual |
|---|---|
| Profesionales vs estudiantes | Turnos, ritmo, salario individual, experiencia y aprendizaje por tarea; contraste 61 ejecutable. |
| Especialización vs flexibilidad | Roles de caja/barra, refuerzo ante fila, equipos, tutoría y movimientos heredados. No se simulan aún todas las estaciones Starbucks. |
| Pedidos remotos | Cola compartida de barra, canal remoto separado, entrega, comisión, empaque. El remoto heredado representa delivery, no exactamente recogida móvil. |
| Registro administrativo vs operación | POS incompleto, cierres agrupados, cortes y cobros independientes, pérdida de red y registros. |
| Diferencias de tolerancia/retorno | Paciencia heterogénea, desistimiento, abandono, hábitos y memoria con diferente efecto en la propensión de visita. |
| Café listo por lote frente a demanda | **Pendiente de implementar** con trabajo de preparación, inventario de bebida, conservación, caducidad, precio y sustitución. No se simula mediante reducción artificial de duración. |
| Recepción anticipada, justicia percibida | Pendiente; medir efectos sobre elección, percepción y abandono sin confundirlos con velocidad. |
| Deuda operativa | Pendiente; la limpieza de mesas heredada no representa una obligación de trabajo diferida. |

Antecedentes de estructura: [UW asignación de recursos](https://ise.washington.edu/files/students/seniorprojects/17starbuckssm.pdf), [UW pedidos móviles](https://ise.washington.edu/files/students/seniorprojects/senior_starbucks.pdf), [Lu et al. 2013, sustitución y espera](https://repositorio.uchile.cl/bitstream/handle/2250/126320/Measuring%20the%20Effect.pdf?sequence=1). No se importan porcentajes de un supermercado como probabilidades del café. Se retienen los mecanismos como preguntas y se contrastarán con datos independientes.

## Contraste 61 (sin Buffalo)

```sh
python -m sdsc.plantillas_urbanas
```

Reforma, idéntica historia hasta 31-dic-2024: desde 1-ene-2025, dos plazas de 7 a 15 de ocho horas versus cuatro plazas de cuatro horas, la misma cobertura nominal por hora y otros turnos intactos. El escenario medio tiempo tiene menor salario por hora, ritmo inicial distinto y experiencia explícita baja. La curva de aprendizaje heredada puede cambiar su ritmo. Son hipótesis no medidas. La comparación informa visitas, espera, ventas, nómina y margen (no utilidad neta). El resultado de una sola semilla es diagnóstico, no prueba de que un tipo de contrato sea mejor. Ver [resultado](urbano-plantillas-61.json).

## Comprobación

[Manifiesto y resultados de la generación](urbano-resultados.json) (información del evaluador). Cada historia contiene 366 días, visitas sin duplicación persona/día, balance de inventario dentro de la tolerancia de exportación y huellas. El contraste comprueba igualdad previa. Pruebas de clima, perfil, API pública, balance, reproducibilidad y prefijo, además de la suite heredada. Todo el código de generación usa el motor de eventos de SDSC y NumPy; no se introducen Mesa, SimPy u OSMnx todavía porque las abstracciones existentes cubren esta primera generación. OpenModelica se reserva al investigador.

Limitaciones: las ventas, tasas de pérdida y los márgenes resultantes aún no están contrastados contra tiendas reales. En particular, las pérdidas por mesa dominan varios casos; algunos tienen pocos abandonos de fila y no son apropiados por sí solos para evaluar una política de cola. No se modificó ese resultado para que Buffalo tenga una tarea fácil.
