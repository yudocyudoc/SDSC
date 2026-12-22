# De la compra al depósito

Perfil opcional [barrio-pagos](../casos/barrio-pagos.json). Mantiene el perfil anterior para replicar el ensayo de observación. En el nuevo perfil una compra genera un folio, uno o más pagos y potencialmente varios intentos. Los depósitos se agrupan por fecha de origen y medio. Una línea de artículo, un intento, una compra y un depósito son unidades distintas.

## Ejecución

Desde la raíz de SDSC:

```sh
python -m sdsc.generar casos/barrio-pagos.json
python -m sdsc.contraste_pagos
python -m unittest discover -s tests
```

El primer comando produce los CSV y el diario interno en verdad/barrio-pagos/movimientos_centavos.csv. El segundo reproduce [cinco comparaciones públicas](pagos.json) con 182 días, la misma semilla e incidentes del 5 de abril al 2 de mayo de 2027 inclusive. Son pruebas de desarrollo. El investigador sólo recibe las proyecciones de la [API restringida](prueba.md).

| Fuente | Puntos | Unidad y cobertura |
|---|---:|---|
| pos | 0 | Artículos por ticket registrado. El campo pago puede ser mixto. La devolución no borra la venta original. |
| cobros | 1 | Parte de pago o reverso en el POS. Comparte sus pérdidas de folios. |
| cortes | 1 | Arqueo diario esperado y contado en efectivo, incluido fondo. |
| terminal | 2 | Registro local de intentos, cobros, anulaciones y devoluciones de débito o crédito. Incluye intentos sin red. |
| banco | 2 | Abono neto por lote, con fecha de origen y fecha de liquidación. Incluye app, excluye efectivo. |

Se habilitan con POST /medir/{tabla} y se leen con GET /datos/{tabla}. Son archivos previos de la operación. La medición de campo sigue siendo prospectiva. La sesión sólo revela los abonos ya realizados. Antes de conciliar, agrupar las líneas de producto y las partes de cobro por separado. Unir filas directamente por ticket multiplica importes. Los intentos sin compra carecen de folio y no deben agruparse como una sola venta. Una parte rechazada puede terminar en efectivo.

## Contraste de cuatro semanas

| Condición | Folios en POS | Compras reales | Fallos de tarjeta | Folios cobrados con tarjeta ausentes del POS | Cortes con diferencia |
|---|---:|---:|---:|---:|---:|
| Base | 2,811 | 2,821 | 42 | 5 | 6 |
| Pérdida de registro del 15 % | 2,380 | 2,821 | 42 | 252 | 28 |
| Terminal sin conexión | 2,321 | 2,328 | 1,603 | 0 | 8 |
| Más errores de efectivo | 2,811 | 2,821 | 42 | 5 | 16 |
| Delivery al 20 % | 2,958 | 2,969 | 28 | 3 | 8 |

Ante la caída de folios, una pregunta útil es si hay cobros aprobados sin ticket o intentos fallidos. Para estos incidentes la terminal aporta ambas señales por dos puntos. El experimento no demuestra que siempre sea la fuente mínima. El efectivo no deja rastro individual independiente del POS. Los descuadres mezclan pérdida de registro y diferencias físicas, incluso pueden compensarse. En el apagón hubo 16,820.65 MXN de abonos por operaciones anteriores. Un depósito no fecha la venta.

## Reglas y límites

- Los importes del diario son centavos enteros. La API usa MXN. Los grupos que dividen pagan partes iguales, con centavos residuales en las primeras. El primer pagador tiene una preferencia estable. Para acompañantes se sortea por visita. La propensión depende del monto por parte y la franja de mañana.
- Un rechazo o la falta de red permite intentar efectivo. Si no se cubre el total se anulan autorizaciones previas, se restituye el inventario reservado y no se prepara el pedido. La cancelación espontánea también precede al servicio. Los reintentos no agregan segundos específicos a la caja en esta versión.
- Sólo cobro y devolucion afectan saldos. Las devoluciones son totales durante la misma jornada y revierten propina, sin recuperar insumos ni comisión. La propina sale para el personal. El comercio absorbe la comisión sobre el total con propina. Las devoluciones de app quedan fuera.
- En efectivo se parte de un fondo de 1,500 MXN cada día. El esperado usa cobros registrados netos. El contado usa el efectivo físico neto más un posible faltante o sobrante de 20 MXN. Se supone retiro diario de excedentes. Sólo el ajuste físico modifica el margen, nunca la diferencia de registro por sí sola.
- Débito, crédito y app liquidan en 1, 2 y 5 días de lunes a viernes respectivamente, sin calendario de feriados bancarios ni depósitos del periodo de calentamiento. Las liquidaciones posteriores al cierre aparecen si se avanza la sesión. En app se descuentan comisión y promoción. El empaque sólo se carga al margen.
- El modelo usa 0.52 como base de propensión a tarjeta, 0.32 de crédito condicionado a tarjeta, 0.24 de división en grupos, 0.025 de rechazo y 0.75 de rescate. La [ENIF 2024, cuadros 5 y 6](https://inegi.org.mx/contenidos/saladeprensa/boletines/2025/enif/ENIF2024_RR.pdf) describe hábitos declarados de personas y no permite estimar estas proporciones por transacción. La comisión de débito de 1.5 % aproxima una referencia de [Banxico para restaurantes](https://www.banxico.org.mx/servicios/tasas-de-descuento-para-tarjetas-de-debito-por-gir/%7BD55B5289-0474-B33F-EA53-212B9EDAAE2D%7D.pdf). El 2.2 % de crédito es un supuesto. Para calibrar hacen falta cortes, estados de cuenta, contrato del adquirente y observación de grupos del mismo local.
