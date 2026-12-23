# Precisión del evaluador en desarrollo

Se reutilizaron dos configuraciones públicas de la demostración (barrio-pagos y barrio-01 con caja lenta), cuatro opciones por configuración y 48 repeticiones pareadas de 91 días. Total de 384 simulaciones. Se dividió el mismo panel en cuatro bloques de 12, dos de 24 y uno de 48 sin cambiar la banda de ±4.5 errores estándar ni la tolerancia. No son estimaciones independientes entre tamaños.

| Repeticiones | Bloques | Evaluaciones inconclusas | Semiancho mediano entre pares de opciones |
|---|---:|---:|---:|
| 12 | 4 | 7/32 (21.9 %) | $4,125.89 |
| 24 | 2 | 2/16 (12.5 %) | $3,261.87 |
| 48 | 1 | 1/8 (12.5 %) | $2,289.22 |

El semiancho se calcula sobre todos los contrastes económicos pareados de cada configuración y bloque. La reducción mediana fue del 44.5 % de 12 a 48. Son dos configuraciones de desarrollo con ocho alternativas en total. No estiman la proporción de decisiones inconclusas que producirá Buffalo ni su desempeño.

En el segundo negocio, mantener quedó inconcluso en los cuatro bloques de 12. Con 48, la banda de pérdida fue de $4,785.78 a $9,292.69 MXN. El umbral de $4,914.78 queda dentro del intervalo. En cambio, reasignar quedó inconcluso en tres de cuatro bloques de 12 y en empate práctico con 48. Se fijan 48 por precisión, sin promesa de resolver todos los casos.

Para reproducir desde la raíz con el mismo entorno de SDSC ejecutar los dos comandos siguientes. El archivo intermedio contiene solo datos públicos de desarrollo.

```sh
python -m sdsc.precision > panel-desarrollo.jsonl
python -m sdsc.precision panel-desarrollo.jsonl
```
