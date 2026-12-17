# SPEC-001 · Registros sintéticos de una cafetería

| Campo | Valor |
| --- | --- |
| Versión | 0.3.1 |
| Fecha | 17 de diciembre de 2026 |
| Estado | Implementada (fase F1) |

**Cambio respecto de 0.2:** se quitan custodio, credenciales, presupuesto, autorizaciones, sellado y aislamiento. El dataset se trata como lo que es: los registros continuos de operación y comportamiento de un negocio, que Buffalo puede consultar completos. La versión anterior queda en el historial, commit `20c85a6`.

**Cambios de 0.3.1, tras la revisión de Astra:** agregar personal ya no altera la asistencia ni las suplencias de los demás; se rechazan turnos imposibles o duplicados; y el folio de comanda sigue el orden de emisión, no el de terminación. En `caso-01` solo cambian los folios y el orden de algunas filas de `comandas`.

## 1. Qué es

Un barrio de personas decide cada día si va a la cafetería. La cafetería las atiende con el personal, equipo e insumos que tiene. La experiencia cambia lo que esas personas harán después. De todo eso queda lo que una cafetería digitalizada registraría.

```text
barrio → llegadas → fila → caja → barra → entrega → memoria y hábito → barrio
                      └── registros: POS, comandas, sensor, inventario, turnos…
```

## 2. Qué debe cumplir el mundo

1. **Demanda separada de las ventas.** Primero se decide la visita y luego, quizá, hay compra. Quien ve la fila y se va existe en el mundo, aunque no en el POS.
2. **Efectos con retraso.** La espera, los faltantes y la calidad cambian la memoria y el hábito de cada persona, y con ello sus visitas de las semanas siguientes.
3. **Conservación.** Cada llegada tiene un solo desenlace. El inventario inicial más entradas, menos consumo y merma, es igual al final.
4. **Repetible.** La misma configuración produce los mismos datos.
5. **Cambios comparables.** Un cambio no altera lo ocurrido antes de su fecha, y el azar de cada persona y día es el mismo con o sin él.

## 3. Registros

| Tabla | Contenido | Imperfecciones |
| --- | --- | --- |
| `pos` | Artículos cobrados, hora, pago y socio, si lo hay | Hora al minuto; algún artículo mal capturado; ventas sin registrar |
| `comandas` | Bebidas pedidas, emisión, cierre y barista | Cierres en bloque o ausentes |
| `sensor` | Entradas y personas en fila cada 5 minutos | Conteos con error: cuando la fila está vacía, a veces marca una persona. En `caso-01`, casi la mitad de las lecturas con fila son falsas |
| `inventario` | Compras, conteos al cierre y merma | Conteos redondeados y días sin contar; la merma de café y leche no se registra |
| `turnos` | Entrada y salida reales de cada persona | — |
| `precios` | Precio y fecha desde la que aplica | — |
| `resenas` | Estrellas que dejan algunos visitantes | Muy pocos opinan |
| `contexto` | Día, festivo, lluvia y temperatura | No incluye lo que el negocio no sabría |

`socio_id` permite seguir el comportamiento en el tiempo de quienes usan el programa de recompensas.

## 4. Verdad

`verdad/` guarda lo que realmente pasó: cada visita con su desenlace, el inventario exacto y los estados diarios (`recurrentes`, es decir, personas con 4 o más compras en 28 días; espera recordada; hábito medio). Los cambios introducidos están en `casos/`.

Única regla: **al evaluar a Buffalo, o a un LLM que investigue, no se le pasan `verdad/` ni `casos/`.** La API no los muestra.

## 5. Procedencia de los números

**Todos los parámetros son supuestos.** Ninguno se ha ajustado todavía con datos reales. Los siguientes pasos son:

1. Tiempos de barra y multitarea, con los datos ya extraídos del video.
2. Forma horaria, semanal y mezcla de productos, con POS públicos **reales**. Maven Roasters no, porque es ficticio.
3. Niveles, con el POS de una cafetería local, si se consigue.

Los patrones usados para ajustar no se usan también para comprobar.

## 6. Después de F1

- Un caso congestionado: `caso-01` tiene solo 4 abandonos en la fila y no sirve para estudiar la paciencia.
- Un encargado que reasigna personal según la fila.
- Costos, salarios y margen.
- Casos con el mismo síntoma y causas distintas.
- Cambios internos del barrio: oficinas que cierran, obras, varios competidores.
- Cancelaciones, pedidos para llevar y entregas a domicilio.
- Adaptador en Buffalo-Lab: su SPEC-005 actual espera jornadas de 60 minutos y otros archivos.

Los datos son sintéticos: sirven para probar métodos, no para afirmar algo sobre cafeterías reales.
