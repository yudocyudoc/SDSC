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
