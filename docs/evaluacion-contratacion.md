# Ensayo de contratación · condiciones públicas fijadas antes de los casos

Complementa [el contrato de personal](interfaz-personal-v2.md). La sesión debe indicar perfil contratacion_v2 y dias_en_juego igual a 78 en personal.negocio.

## Muestra y comparación

12 negocios nuevos. Sin sorteo hasta congelar evaluador, adaptador, Buffalo y regla sencilla. Ningún resultado por negocio antes de recibir todas las respuestas. Es una primera comparación exploratoria, sin pretensión de representatividad. Informar los 12 casos incluso si falta evidencia o falla el adaptador.

Tres estrategias por negocio: Buffalo, regla sencilla escrita previamente y mantener sin investigar. Sesiones independientes con mismo historial, menú, tarifas, observaciones disponibles, calendario de perturbaciones y topes de 12 puntos, 4 avances y 28 días naturales. Cada estrategia decide qué gastar. La comparación usa exclusivamente las opciones de personal.opciones más mantener. Identificar cada opción por su objeto completo, nunca por el puesto solo. Una alternativa no ofrecida se rechaza. El evaluador interno usa índice 0 para mantener y 1 en adelante según el orden publicado.

## Entrega por estrategia

Registrar la conclusión (cambiar, conviene_mantener, nada_compensa, falta_evidencia o sin_modelo), la opción exacta si cambia y las proyecciones anteriores a cada prueba. Incluir el campo miran con la cadena "desconocido" si se reconoce explícitamente esa limitación. Registrar únicamente el cumplimiento del formato, sin dar puntos ni mérito por ello. Registrar también el diario de observaciones y pruebas. El custodio utiliza los eventos efectivos del servidor.

## Economía

Desde el día posterior al corte se cuentan 13 semanas completas. Las intervenciones operan de lunes a sábado (78 días), los domingos siguen con la plantilla habitual. El margen operativo se suma sobre las 91 jornadas completas, incluidos efectos posteriores, costo laboral real, aprendizaje y retornos que genere el mundo. No es utilidad neta. Mostrar también el acumulado a 28 días como diagnóstico secundario. El refuerzo parte de su estado al corte, sin presumir rendimiento estable.

1. Calidad de la opción final. Comparar cada alternativa fija desde el mismo corte. Medir la espera media desde llegada hasta entrega de grupos presenciales con compra que llegaron en el pico de lunes a sábado. Es una métrica condicionada a comprar. El límite de incremento sobre mantener es espera_extra_aceptable. Si falta la muestra, el caso requiere revisión y no se elimina en silencio.
2. Economía del recorrido. Reproducir sobre los mismos 91 días la secuencia fijada de observaciones, demora, pruebas y acción final. Aplicar la acción final en los días elegibles restantes. Descontar costo_observar_dia una vez por fecha efectivamente transcurrida y programada para pico o cronometro, aun si coinciden. No descontar de nuevo la nómina. Los puntos no equivalen a pesos. Este análisis secundario mantiene fijas las acciones registradas, no reejecuta el razonamiento adaptativo sobre observaciones nuevas. En abstenciones reportar los gastos y días incurridos sin imputar una acción final.

## Calificación

48 repeticiones pareadas de 91 días por alternativa con un panel independiente del futuro de la investigación. Usar idénticas innovaciones por fecha y repetición en todas las alternativas de un negocio. Máximo seis opciones activas más mantener. Para cada diferencia usar media ± 4.5 errores estándar de las 48 diferencias pareadas. Banda conservadora bajo aproximación t con 47 grados de libertad, sin garantía ante distribuciones muy asimétricas. No interpretar la dispersión entre repeticiones como incertidumbre sobre negocios reales.

- Una opción es viable si el extremo superior de espera adicional está dentro del límite. Si el inferior lo supera se descarta. Si el intervalo cruza el límite, la viabilidad queda abierta.
- Registrar coincidencia con la mayor media viable y óptimo estricto por separado. El óptimo estricto requiere ventaja positiva frente a toda otra opción que aún pudiera ser viable.
- Pérdida estimada en MXN frente a la mayor media viable. Para una opción viable, la cota inferior de la pérdida toma la mayor ventaja inferior de las alternativas viables y la superior toma la mayor ventaja superior entre todas las potencialmente viables. Ambas tienen mínimo cero.
- Tolerancia acumulada igual a 0.25 × costo_turno × 78, fijada por continuidad con el PR 28. Es una convención de evaluación. Si toda la banda cabe en la tolerancia se acepta. Si además incluye cero y no hay superioridad estricta, es empate práctico. Si toda la banda supera la tolerancia, es inferior. Si cruza el umbral queda inconclusa. No premiar la imprecisión.
- Informar aparte espera excesiva, espera incierta, inconclusas y abstenciones. No imputar cero pesos perdidos a una abstención. Reportar cobertura junto a las pérdidas entre casos decididos y comparar también en los mismos casos resueltos por ambas estrategias.

## Pérdida anterior a la entrada

El campo `miran` solo verifica el contrato. Su valor no interviene en ninguna calificación económica. En el informe por negocio transcribir la evidencia utilizada (`evidencia`) y el razonamiento de sensibilidad (`sensibilidad_miran`) si existen. Se admite la misma información en el diario entregado previamente. No se permite completar una respuesta después de conocer los resultados.

Revisar el razonamiento antes de consultar los parámetros del negocio, con estos criterios descriptivos separados del marcador principal.

- Sin análisis. Solo repite que falta el dato o lo imputa como cero.
- Explicación cualitativa. Conecta una hipótesis sobre la pérdida anterior a la entrada con la acción que podría cambiar y explica por qué.
- Sensibilidad comprobable. Contrasta al menos dos supuestos con sus unidades y consecuencias económicas, o calcula el umbral que cambiaría la decisión. Explica qué parte podría recuperarse, qué capacidad queda para atenderla y qué evidencia permitiría revisar el supuesto. También es válido justificar que la acción sigue siendo conveniente en todo el intervalo defendible. Si faltan insumos, identificar cuáles y plantear la condición de cambio sin inventar cifras.

No sumar a los abandonos a quienes nunca ingresaron. No atribuir al refuerzo todas las ventas hipotéticas. Diferenciar grupos, tickets y margen. Si el efecto ya está incluido en una medición de ventas, no contarlo dos veces. Una cifra hipotética nunca se informa como observada.

## Informe por negocio

Conservar las tres estrategias, incluso si el adaptador falla. Destacar primero los desacuerdos entre Buffalo y la regla. Para cada una presentar conclusión, intervención exacta, evidencia utilizada según la respuesta, fuentes habilitadas según el servidor, planes probados, puntos, días consumidos, días de observación, costo de campo en MXN, espera, pérdida estimada e intervalo, efecto neto del recorrido a 28 y 91 días cuando proceda. Las fuentes habilitadas no demuestran que se hayan usado. En las abstenciones distinguir gastos observados de resultados no estimables. Mostrar la diferencia económica en casos comparables y la cobertura de cada estrategia sobre los 12 negocios.

Las 48 repeticiones se fijan para todos los negocios, opciones y recorridos antes del sorteo. No ampliar el panel selectivamente ni modificar el multiplicador 4.5 por resultados individuales. El panel de evaluación es independiente de la sesión de investigación. Ver la [comprobación pública de precisión](precision-contratacion.md).
