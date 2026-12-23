# Rotación y práctica en la cafetería sintética

Desde la raíz del proyecto se puede ejecutar un ejemplo con dos relevos en la misma plaza.

```python
import json
from pathlib import Path
from sdsc.mundo import simular

c = json.loads(Path("casos/barrio-pagos.json").read_text())
c["fin"] = "2027-01-23"
c["aprendizaje"] = {
    "altas": [
        {"fecha": "2027-01-06", "plaza": "E03", "persona": "N1"},
        {"fecha": "2027-01-18", "plaza": "E03", "persona": "N2",
         "experiencia": {"espresso": 120}}
    ],
    "tutorias": [
        {"fecha": "2027-01-06", "tutor": "E02", "aprendiz": "N1",
         "tarea": "leche", "minutos": 20}
    ]
}
r = simular(c)
print(r["tutorias"])
print([x for x in r["practica"] if x["persona"] in ("N1", "N2")])
```

Sin la clave aprendizaje sigue funcionando el motor anterior. Con ella, a partir del primer día observado se contabilizan cobro presencial (intentos, incluso sin venta), espresso (incluye americano), leche, otras_bebidas y alimentos preparados. Una operación de barra en el resumen corresponde a un lote, el tiempo se divide entre sus artículos. Cada artículo cuenta como una repetición. La mediana mezcla complejidad y condiciones de operación. No sirve para calificar a alguien.

La plaza corresponde al identificador original de la plantilla. El relevo conserva los horarios y el patrón de asistencia de la plaza y recibe una identidad nueva. No se simulan vacantes ni renuncias espontáneas. Los nuevos integrantes empiezan con cero repeticiones salvo experiencia explícita. El personal previo parte con cinco veces la escala. Para cada persona y tarea, el multiplicador de tiempo es 1 + demora × exp(−experiencia / escala). Los supuestos editables son demora 0.30, escala 180 y olvido 0.002 por día completo sin practicar. No están calibrados con trabajadores reales.

Una tutoría requiere coincidencia efectiva. Si no cabe en el turno, se omite. Durante la sesión ambos conservan el sueldo y quedan fuera del servicio. Cada minuto guiado equivale por hipótesis a una repetición. Solo se permite una sesión diaria por integrante. Si queda un puesto sin atender, puede acumularse fila. El modelo no valida la pericia de quien enseña.

Los resultados de práctica y tutorías se quedan en el simulador privado. La matriz de acuerdos del equipo se mantiene independiente. Los niveles de autonomía, la resolución de incidentes y la calidad requieren revisión humana. No se deducen de la duración del servicio.
