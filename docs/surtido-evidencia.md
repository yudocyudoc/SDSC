# Fase 6: sustitución, disponibilidad y retorno

## Pregunta de investigación

Una venta parcial puede parecer una venta normal en POS; un artículo
alternativo puede recuperar margen sin lograr que el cliente vuelva. ¿Se
distingue entre efecto inmediato y pérdida posterior? ¿Existen alternativas
cuando el cuello es un insumo compartido?

SDSC es el generador de realidades, no el investigador. La extensión es
opcional, solo para el menú rico de barrio. No altera OpenModelica.

## Antecedentes

- Fitzsimons (2000), [Consumer Response to Stockouts](https://doi.org/10.1086/314323),
  cuatro experimentos de laboratorio: el efecto sobre la satisfacción con
  la decisión y la tienda elegida después depende del compromiso con el
  artículo ausente y la dificultad de elegir. Distingue satisfacción con
  la elección de satisfacción con el consumo del producto finalmente
  seleccionado. En determinados contextos un faltante incluso puede
  simplificar la elección; no hay un efecto negativo universal.
  Se consultó el resumen y extractos del [artículo](https://people.duke.edu/~gavan/bio/GJF_articles/stockouts_jcr_00.pdf).
- Zinn y Liu (2001), [Consumer Response to Retail Stockouts](https://doi.org/10.1002/j.2158-1592.2001.tb00159.x):
  distingue sustitución, aplazamiento y salida; predominan factores
  situacionales. No existe una tasa única derivable para cafeterías.
- Hoang y Breugelmans (2023), [Sorry, the product you ordered is out of stock](https://doi.org/10.1016/j.jretai.2022.06.006):
  experimentos de compra simulada con más de 3,000 hogares, muestran
  que el atributo de coincidencia y las compras previas importan para
  aceptar sustitutos. Contexto de supermercado en línea; no se trasladan
  tasas a CDMX.
- Koos y Shaikh (2019), [Dynamics of consumers' dissatisfaction due to stock-outs](https://doi.org/10.1016/j.ijpe.2018.09.029):
  modelo de evolución de insatisfacción individual y acciones ante
  faltantes. Referencia estructural, no calibración de la función aquí.
- [Customer Behavioral Intention: Influence of Service Delivery Failures and Service Recovery in Malay Restaurants](https://doi.org/10.1016/j.sbspro.2013.11.013):
  antecedente de restaurante que distingue problemas de proceso y
  resultado, incluyendo artículos del menú no disponibles. No se usa
  como estimación causal de retorno.

Se consultaron resúmenes/extractos, no se afirma una revisión exhaustiva
del texto completo de todos los estudios.

## Separación ontológica

1. Línea solicitada (tras la elección voluntaria preexistente de café de lote).
2. Disponibilidad física al llegar a caja.
3. Alternativa explícitamente ofrecida, si la política y el inventario lo permiten.
4. Aceptación o rechazo (elegido no equivale necesariamente a pagado).
5. Pago y entrega siguen el motor existente, incluida anulación y devolución de stock.
6. Memoria de incertidumbre sobre surtido, distinta de espera recordada,
   hábito y calidad del producto. No se registra como si fuera un hecho administrativo.

El motor ya permitía que la compra de un grupo fuese parcial y que una
compra vacía terminase en sin_producto. No añade una regla de abandonar toda
la cesta si falta la bebida principal, compras deliberadamente pospuestas,
sustitución espontánea adicional, ni efecto positivo de faltantes.
El tiempo de conversación en caja, alergias y disponibilidad de otros
competidores tampoco se simulan. Las alternativas son hipótesis de
elección para el menú sintético, no equivalencias de ingredientes ni
consejos para ofrecer alimentos reales.

## Estructura

```mermaid
flowchart LR
    F[Faltantes] -->|+| E[Experiencia de indisponibilidad]
    O[Alternativas disponibles] -->|+| A[Aceptación]
    A -->|−| E
    A -->|+| V[Artículos vendidos]
    E -->|+| D[Desconfianza recordada]
    D -->|−| R[Probabilidad de volver]
    R -->|+| C[Demanda]
    C -->|+| F
    D -->|+| Q[Olvido]
    Q -->|−| D
    V -->|+ demora| P[Pedido basado en ventas]
    P -->|+| I[Disponibilidad]
    I -->|−| F
    I -->|+| V
```

B1: a mayor desconfianza, menor demanda y potencialmente menos faltantes
(si lo demás permanece igual). B2: olvido de la experiencia. El vínculo
de ventas a pedidos de frescos puede reforzar la escasez. Los bucles
coexisten con la espera, capacidad y hábitos históricos.

## Especificación matemática

Compromiso c_i uniforme [0,1] por líder de grupo/posición de la población,
estable hasta que esa persona se muda; se genera con flujo de azar
separado, sin inferirlo de edad u ocupación. La aceptación condicional
usa un uniforme de la visita (compartido por sus líneas), y probabilidad
p_acepta*(1-c_i). Las ofertas requieren política activa, alternativa
factible por inventario, y precio <= 1.2 veces el original (sensibilidad).
Se ofrece la primera alternativa disponible del mapa fijo. No se
sustituye leche animal por vegetal, ni al revés. Americano/espresso y
cuatro bebidas con leche comparten familias, y el cuernito/chapata
son dos opciones saladas; el mapa no certifica equivalencia.

En la visita a caja cada línea tiene carga L=0 si es original, r=.25
si se acepta alternativa u L=1 si queda sin surtir; la primera línea
(aproximación del motivo principal) pesa 2, las demás 1. Experiencia
E=(.5+.5 c_i) * media ponderada de L, en [0,1]. Es conocimiento de
disponibilidad recibido en caja, no satisfacción con bebida consumida.
Si se cancela el medio de pago, la indisponibilidad ya comunicada se
conserva; se distingue aceptación de sustituciones efectivamente pagadas.

d_i en [0,1] es desconfianza acumulada, inicia en cero antes de calentamiento,
se reinicia para personas nuevas. Al comenzar cada día:
d_i <- d_i * 2^(-1/H). Después de la experiencia en caja:
d_i <- d_i + alpha*(E-d_i).
Se resta w*d_i al logit de la próxima visita. No hay actualización de
desconfianza para quien no llega a caja; solo decae con tiempo. Una visita
con surtido completo contribuye a disminuirla. La actualización de
hábito preexistente se mantiene (ya podía penalizar no comprar);
el nuevo canal es adicional, no separable automáticamente en registros.

p_acepta=.9 o .2, alpha=.35, H=21 o 60 días, w=0 o 3 son valores de
sensibilidad explícitos, no estimados. La confianza no pretende
representar toda la satisfacción del cliente. Con w=0 puede existir
la traza de experiencia sin cambiar demanda. El peso de retorno de
clientela de las fases anteriores es independiente: el perfil
sin_retorno_operativo apaga sus tres pesos históricos, no este nuevo
canal. La selección de cesta rica mantiene su azar secuencial histórico;
comparar pasados idénticos garantiza ausencia de anticipación, no que
los sorteos de cestas futuras sean todos idénticos cuando cambian visitas.

## Mundos

| Perfil | Alternativas activas | p_acepta (condicional base) | w |
|---|---|---:|---:|
| historico | no hay nuevo mecanismo | — | — |
| sin_efecto | no | 0 | 0 |
| solo_sustitucion | sí | .9 | 0 |
| solo_memoria | no | 0 | 3 |
| ambos | sí | .9 | 3 |
| memoria_larga | sí | .9 | 3 (H=60) |
| sustitucion_baja | sí | .2 | 3 |

```bash
python -m sdsc.generar_surtido --semilla 1234 --salida /tmp/surtido
python -m sdsc.generar_surtido --semilla 1234 --salida /tmp/surtido-cruce \
  --abasto historico caducidad_larga --clientela historico retorno_debil \
  --llegadas historico grupos_portland --servicio historico caja_santa_fe \
  --deterioro historico ambos
python -m herramientas.diagnostico_surtido
```

35 configuraciones (abasto de 5 días por defecto); 1,120 configuraciones
en el cruce de ejemplo, no 1,120 simulaciones de años completos.
Para referencia histórica exacta, elegir ambos perfiles historico.
Los manifiestos privados no se entregan a investigador ciego.

## Contrato de evidencia y API

Tres trazas privadas en verdad/: surtido_real (líneas), experiencia_surtido_real
(grupo que llegó a caja y aprendizajes) y surtido_diario (agregados
poblacionales). En abasto_real/faltantes_real de la fase 5 se conserva
el intento de artículo original agotado, incluso si se sustituye después.
Faltantes = sustituidas + omitidas; no confundir artículos con grupos.

Nuevo instrumento público muestra_surtido: observación de una muestra de
grupos presenciales que llegan a caja, con hora, primer artículo,
artículos agotados observados, conteos pedidas/faltantes/ofertas/
sustituidas/omitidas y pago observado. No contiene identidad, compromiso,
severidad, confianza verdadera o resultado contrafactual. Se muestrea
con el parámetro de barrio y omisión de grupos existentes; los conteos
de una visita capturada son exactos (simplificación). Excluye delivery
y a quien no llegó a caja. Sin agenda solo se genera en ventana de
observación declarada; con agenda sellada solo en horas/días contratados.

API local: GET /capacidades/{caso}, GET /datos/{caso}/muestra_surtido;
POST /experimentos con cambio {tipo:"surtido", desde, hasta,
ofrecer_alternativas:true}. No se admiten cambios directos de preferencias,
vida media o peso de retorno. Se normaliza pago_observado al mismo texto
en CSV y experimento de API local (antes True vs 1); custodio entrega booleano.

Custodio: POST /medir/muestra_surtido con plan {dias,desde,hasta} cuesta
tres puntos (supuesto de costo), genera solo observación prospectiva. GET
/datos/muestra_surtido lee lo autorizado. POST /experimento:
```json
{"dias":14,"accion":"surtido","plan":{"ofrecer_alternativas":true},"prediccion":"Más artículos pagados por cada faltante"}
```
Consume cupo y no modifica historia. Precio de alternativas y sensibilidad
de aceptación permanecen privados. Ninguna API entrega las trazas reales.

## Diagnóstico de política y sensibilidad

Roma: pedidos de frescos multiplicados por .4 del 1 al 14 de febrero.
Reforma: proveedor de leche con surtido .25 y retraso de un día en ese
intervalo. Se restaura la política previa el 15; eso no implica que stock,
pedidos adaptativos u hábitos regresen inmediatamente. 2 pesos de memoria
(0 y 3) por zona y 3 brazos: control, escasez sin ofrecer, escasez con
oferta temporal. En ambos pesos la probabilidad de aceptar es la misma;
todos comienzan con oferta desactivada. Comparaciones dentro de cada
familia tienen exactamente el mismo enero y calentamiento. Entre pesos
no se exige identidad por el mecanismo activo ya en el calentamiento.

| Zona | w | Brazo | Compras 1–14 feb | Faltantes | Ofertas | Sustituciones pagadas | Margen 1–14 feb (MXN) | Compras marzo | Compradores de enero que compraron en marzo |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| roma | 0.0 | control | 2065 | 124 | 0 | 0 | 81027.46 | 4896 | 1065 |
| roma | 0.0 | escasez | 2088 | 570 | 0 | 0 | 78627.74 | 4930 | 1064 |
| roma | 0.0 | oferta | 2088 | 574 | 11 | 6 | 78757.97 | 4922 | 1063 |
| roma | 3.0 | control | 2022 | 103 | 0 | 0 | 81343.77 | 4818 | 1057 |
| roma | 3.0 | escasez | 2025 | 548 | 0 | 0 | 76166.07 | 4865 | 1057 |
| roma | 3.0 | oferta | 2018 | 551 | 14 | 5 | 75452.67 | 4886 | 1060 |
| reforma | 0.0 | control | 2157 | 148 | 0 | 0 | 80474.19 | 4923 | 928 |
| reforma | 0.0 | escasez | 1984 | 491 | 0 | 0 | 63434.37 | 4818 | 934 |
| reforma | 0.0 | oferta | 1986 | 503 | 27 | 13 | 63555.19 | 4805 | 932 |
| reforma | 3.0 | control | 2116 | 134 | 0 | 0 | 77156.55 | 4794 | 904 |
| reforma | 3.0 | escasez | 1966 | 410 | 0 | 0 | 63032.24 | 4708 | 907 |
| reforma | 3.0 | oferta | 1965 | 416 | 22 | 9 | 63177.31 | 4697 | 907 |

Las 12 corridas terminaron y las cuatro ternas conservaron huellas
de enero idénticas. Con w=3, Roma ofreció 14 sustitutos ante 551 líneas
faltantes y pagó 5; Reforma ofreció 22 ante 416 y pagó 9.
La mayoría de sustitutos no era factible o no estaba en el mapa/precio.
No se atribuye toda la diferencia a compartir insumo; también inciden
el límite de precio y el mapa fijo. No es una tasa de aceptación de la
población real. La oferta no garantiza aumento de margen ni de tickets.
La hipótesis de efecto persistente de memoria no se confirma claramente:
en marzo, Roma con escasez y w=3 tiene 47 compras más que su control;
Reforma 86 menos. También existen diferencias con w=0, y la cohorte de
enero no muestra una caída consistente. Son dos casos públicos, ni las
magnitudes ni los signos validan causalidad externa. No se ajustan
parámetros para obtener un resultado esperado.

[Detalle por periodo, incluidas trazas agregadas de desconfianza y
denominador de cohorte](surtido-diagnostico.json).

## Verificación de ingeniería

118/118 pruebas en verde. Incluyen equivalencia de realidad del perfil
sin efecto, memoria sin anticipación en día inicial, conciliación de
líneas elegidas/pagadas e inventario, pasado de la intervención, ausencia
de variables privadas en API, y observación prospectiva del custodio.
Verificadas también las dos API por peticiones HTTP locales (autorización,
descubrimiento, intervención, ausencia de acceso a trazas y consulta de
medición autorizada). Huellas de 21 días más calentamiento sin cambios
en caso-01, vivo-reforma, y vivo-roma con abasto/caducidad corta y
deterioro/ambos, desactivado solo el nuevo mecanismo. No desplegamos
servidor remoto ni cambiamos main.
