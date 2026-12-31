# Fase 5: abastecimiento, inventario y caducidad

## Pregunta

¿Una caída de ventas se explica por demanda, capacidad de servicio o por falta
de productos? ¿Reducir merma mejora el resultado o solo restringe la oferta?
Esta fase modifica la realidad sintética de SDSC; no diseña el investigador
ni modifica sus modelos OpenModelica.

## Evidencia de estructura, no calibración local

- [University of Texas, Inventory Theory, §25.6](https://utw11041.utweb.utexas.edu/ORMM/supplements/units/inventory/inventory.pdf#page=40):
  considerar existencias y pedidos en tránsito para la reposición.
- [National Environment Agency, Food Waste Minimisation Guidebook for Food Retail Establishments](https://www.nea.gov.sg/docs/default-source/our-services/waste-management/food-waste-minimisation-guidebook-for-food-retail-establishments.pdf#page=13):
  rotación por recepción o vencimiento; distinguir vida útil y almacenamiento.
- Brancoli et al. (2019), [Bread loss rates at the supplier-retailer interface](https://doi.org/10.1016/j.resconrec.2019.04.027), datos de
  380 tiendas suecas y una panadería: las condiciones de devolución y
  quién asume la merma afectan los incentivos. No se transfieren tasas a CDMX.
- Mesiranta et al. (2025), [Reducing bread surplus and waste at the bakery-retail interface in three European countries](https://doi.org/10.1016/j.clwas.2025.100433):
  estudio cualitativo de Finlandia, Italia y Suecia; medición de desperdicio,
  surtido, calendarios y acuerdos de compra, intercambio de datos.
- Koos y Shaikh (2019), [Dynamics of consumers' dissatisfaction due to stock-outs](https://doi.org/10.1016/j.ijpe.2018.09.029):
  faltantes pueden causar sustitución, postergación, abandono o cambio
  de comercio. No se incorpora su calibración al café.

Los intervalos 2 y 5 días son **sensibilidades sintéticas**, no instrucciones
de conservación, caducidad real de leche o seguridad alimentaria. La vida
restante se asigna en recepción; no se conoce apertura de envase,
temperatura ni caducidad por proveedor. No se supone que leche y avena
tengan la misma vida útil en el mundo real.

## Hallazgos de la auditoría

El motor previo ya poseía existencias, compras con demora, cambios ocultos
de proveedor, consumo por receta, desperdicio diario de productos frescos,
aproximación de merma aleatoria para café y leches, costos y compras
parciales. Conservamos esa versión íntegra para regresión.

La regla previa disparaba por existencias + tránsito, pero solicitaba meta
menos existencias; podía sobrepedir por no deducir tránsito de la cantidad.
El pedido de pan se adapta a unidades vendidas (no demanda insatisfecha).
Se mantiene explícitamente esa política para poder examinar el bucle,
no se le da al encargado acceso a demanda verdadera.

## Niveles y flujos

```mermaid
flowchart LR
    O[Orden] --> P[En tránsito]
    P -->|Recepción| I[Existencias utilizables]
    I -->|Consumo| V[Venta]
    I -->|Caducidad| M[Merma]
    I -->|+| IP[Posición de inventario]
    P -->|+| IP
    IP -->|−| O
    I -->|+| D[Disponibilidad]
    D -->|+| V
    V -->|+ demora| PP[Pedido de frescos por ventas previas]
    PP -->|+| I
```

B1: la orden eleva tránsito y la posición reduce necesidad de pedir.
R1: menos existencias de frescos pueden reducir ventas, lo cual reduce
pedidos futuros y disponibilidad. El lazo es una posibilidad estructural,
no garantiza colapso. La venta de pan influye en el pedido por una media
móvil de cuatro días, con mínimo de ventas y sumando un colchón.

Nuevo perfil opcional:
- Define posición = existencias + unidades confirmadas en tránsito.
  Si posición < punto de pedido, solicitar max(0, meta − posición),
  redondeado. Sin pedidos atrasados de clientes: ventas perdidas.
- Usa lotes con días hasta salida por caducidad de leche y avena.
  Primero caduca al abrir, llegan compras, se consume durante el día.
  Al cerrar se reparte el consumo neto a los lotes por vencimiento.
  Equivalente a FEFO durante el día porque no hay recepción intradía;
  también contempla rollbacks de pagos. Con vida=0 se conserva merma
  estocástica anterior. No se duplica merma por caducidad y azar.
- El pan sigue llegando por la mañana y sobrantes se desechan al cerrar.
  El factor de política multiplica la compra diaria calculada, no
  cambia la preferencia del cliente ni conserva artificialmente el pan.
- Faltantes privados son intentos de líneas en caja que no se pudieron
  surtir, no clientes distintos ni ventas adicionales seguras. En casos
  ricos puede haber una venta parcial. No se agrega sustitución nueva
  ni penalización de retorno por producto omitido. El mundo histórico
  conserva sus sustituciones existentes.
- Las unidades confirmadas se conocen al emitir la orden (supuesto de
  confirmación del proveedor); la fecha prevista es la fecha nominal.
  Se aplican cambios de proveedor preexistentes sin exponer el retraso
  futuro. No hay identificador que ligue órdenes a recepciones; no es un
  sistema contable completo. Pan no genera orden administrativa separada.

Balance: inicial + recibido − consumo − merma = final. La caducidad de
apertura se resta una sola vez del stock y cuenta como merma en el balance.
El margen previo reconoce consumo y merma, no flujo de caja completo,
intereses, costo de capital, compras urgentes ni espacio refrigerado.

## Escenarios y reproducción

| Escenario | Política | Vida sintética leche/avena |
| --- | --- | --- |
| historico | anterior | anterior |
| posicion | posición | merma aleatoria anterior |
| caducidad_corta | posición | 2 días |
| caducidad_larga | posición | 5 días |
| pan_ajustado | posición; factor pan .85 | 5 días |
| pan_amplio | posición; factor pan 1.2 | 5 días |

```bash
python -m sdsc.generar_abasto --semilla 1234 --salida /tmp/abasto
python -m sdsc.generar_abasto --semilla 1234 --salida /tmp/abasto-cruce \
  --clientela historico retorno_debil --llegadas historico grupos_portland \
  --servicio historico caja_santa_fe --deterioro historico ambos
python -m herramientas.diagnostico_abasto
```

30 configuraciones base y 480 del cruce verificado. No se simularon todos
esos años. Configuraciones, manifiesto y trazas verdaderas son privadas.
Semillas diagnósticas son públicas; no constituirán evaluación ciega.
Se mantienen casos existentes y sus registros.

## API

La API local de desarrollo (`python -m sdsc.api 8000`) y el custodio
(`sdsc.prueba`) son superficies distintas; la primera no es una frontera
de ensayo ciego.

**API local**: GET /capacidades/{caso} lista archivos públicos presentes
(no solo tablas del esquema) y tipos/campos de cambio aceptados.
GET /datos/{caso}/pedidos_insumos devuelve órdenes de insumos, con unidades
kg, L o pza como inventario; campo cantidad_confirmada y fecha_prevista.
inventario sigue mostrando recepción como tipo compra, conteos ruidosos
y merma cuando se registra, no saldo exacto. También se incorporan
las fuentes públicas de barrio omitidas (observacion, banqueta, muestra,
entrevista); entrevista no tiene fecha, rechaza filtro temporal. Terminal
no financiero conserva columnas comunes y nulos en campos financieros.
Ejemplo (caso habilitado y generado previamente):

```json
{"caso":"ID_DEL_CASO","hasta":"2024-12-31","cambio":{"tipo":"abasto","desde":"2024-02-01","hasta":"2024-02-29","pan_factor":0.7},"prediccion":"Menos merma; contrastar surtido y margen"}
```

POST /experimentos; luego consultar /datos/{caso}/{tabla}?experimento=ID.
El cambio únicamente permite punto_factor, meta_factor, pan_factor
(acotados .1–3; meta_factor >= punto_factor es una restricción
conservadora suficiente, no necesaria). No permite alterar vidas útiles
ni verdad oculta. No cambia contratos de acciones anteriores.

**Custodio**: /estado anuncia las fuentes nuevas solo en casos con abasto.
POST /medir/inventario y /medir/pedidos_insumos consumen un punto cada una
(supuesto experimental, no costo observado), luego GET /datos/{tabla}.
Repetir la autorización no cobra. POST /experimento permite:
```json
{"dias":14,"accion":"abasto","plan":{"pan_factor":0.7},"prediccion":"Menos merma sin perder margen"}
```
Requiere autenticación, cupo y predicción; solo futuro, preserva historia.
No se exponen abasto_real, faltantes_real, estado de lotes ni trazas de
otras fases. Los CSV privados se conservan bajo verdad/. No hay servicio
remoto desplegado o migración a main en este cambio.

## Diagnóstico (febrero 2024)

Roma y Reforma, vida de 5 días; mismo enero en cada familia, y política
de compra de pan con factor 1, .7, o 1.3 desde febrero. Dos corridas
adicionales con vida de 2 días durante todo el calentamiento e historia;
no son intervenciones con pasado idéntico, solo sensibilidades.

| Zona | Factor pan | Pan recibido | Pan merma | Líneas faltantes pan | Ventas MXN | Margen MXN |
|---|---:|---:|---:|---:|---:|---:|
| roma | 1 | 1997 | 470 | 108 | 462190 | 176054.99 |
| roma | 0.7 | 1027 | 50 | 673 | 437674 | 176207.12 |
| roma | 1.3 | 2685 | 1088 | 38 | 465288 | 160545.25 |
| reforma | 1 | 1977 | 469 | 201 | 469605 | 163236.92 |
| reforma | 0.7 | 999 | 71 | 823 | 445536 | 163919.51 |
| reforma | 1.3 | 2757 | 1087 | 32 | 478075 | 149878.54 |

La reducción del factor a .7 reduce recibos aproximadamente a la mitad:
la política aprende de ventas censuradas por disponibilidad. En Roma
la merma cae de 470 a 50 piezas, pero aumentan faltantes de 108 a 673
líneas y las ventas caen 24,516 MXN; margen apenas sube 152.13 MXN.
El incremento a 1.3 recupera disponibilidad, pero su costo en merma
reduce margen. En Reforma se observa la misma dirección. No es una
recomendación: faltan reacción a compras parciales, costo de capital,
costo del tiempo de pedido, alternativas de devolución y pruebas nuevas.

Con vida de 2 días en lugar de 5, se desechan 498.71 L de leche en Roma
y 468.21 en Reforma durante febrero, frente a cero en los perfiles de
5 días; Roma tiene 138 líneas con falta de leche y Reforma cero.
Magnitudes de sensibilidad generadas por parámetros arbitrarios y
política de reposición existente, no estimaciones empíricas.

[Resultados completos](abasto-diagnostico.json). Se verificaron las dos
familias de política con huellas idénticas de enero; tres casos
históricos (caso-01, vivo-roma y vivo-reforma) también conservaron
huellas exactas de 21 días con calentamiento habitual, antes y después.

## Verificación de ingeniería

112/112 pruebas unitarias y regresión. Además, prueba HTTP local de
descubrimiento, consulta y aplicación de política; prueba HTTP del
custodio con autorización, rechazo de lectura sin permiso, rechazo de
tabla privada, autorización de órdenes, intervención y prefijo intacto.
Sin cambios en OpenModelica. El banco diagnóstico terminó 8/8.
