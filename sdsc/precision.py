"""Ejecutar con python -m sdsc.precision. Solo negocios públicos de desarrollo."""
import json
import random
from pathlib import Path
from statistics import median
from collections import Counter
import sys

from . import evaluar_personal as ev, ensayo
from concurrent.futures import ProcessPoolExecutor


def negocio(nombre, lenta=False):
    c = json.loads(Path("casos", nombre+".json").read_text(encoding="utf8"))
    if lenta:
        c["cambios"].append(dict(tipo="local", desde=c["inicio"], demora_caja=3.3))
    c.update(fin="2027-01-24", interfaz_personal=2, ensayo=ensayo.PERFIL,
             negocio_declarado=dict(horas_minimas_turno=4, dias_en_juego=78, inicio_pico=8,
                                    fin_pico=11, costo_turno=252.04, costo_observar_dia=150,
                                    espera_extra_aceptable=2),
             opciones_ensayo=[dict(accion="contratar", puesto="caja", inicio=8, fin=12),
                              dict(accion="reasignar", codigo="T2", puesto="caja", inicio=8, fin=10),
                              dict(accion="mover_turno", codigo="T2", puesto="barra", inicio=12, fin=18)])
    return c


def medir():
    rng = random.Random(101)
    panel = [[rng.getrandbits(63) for _ in range(ev.DIAS)] for _ in range(48)]
    casos = [negocio("barrio-pagos"), negocio("barrio-01", True)]
    for c in casos:
        ev.validar(c)
    trabajos = [(c, rep, i, []) for rep in panel for c in casos for i in range(4)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for j, dato in enumerate(pool.map(ev.corrida, trabajos)):
            print(json.dumps([j//8, j//4%2, j%4, dato]), flush=True)


def resumen(ruta):
    """Panel anidado y bloques disjuntos. Las unidades son opciones, no negocios nuevos."""
    datos = {}
    for linea in Path(ruta).read_text().splitlines():
        r, c, i, fila = json.loads(linea)
        if (r,c,i) in datos:
            raise ValueError("Fila duplicada")
        datos[r,c,i] = fila
    if len(datos) != 48*2*4:
        raise ValueError("Panel de desarrollo incompleto")
    for n in (12,24,48):
        total = Counter()
        anchos = []
        for inicio in range(0,48,n):
            for c,cfg in enumerate([negocio("barrio-pagos"), negocio("barrio-01", True)]):
                filas = [[datos[r,c,i] for r in range(inicio,inicio+n)] for i in range(4)]
                salida = [ev._calificar(cfg,filas,i,"desconocido",n) for i in range(4)]
                estados = [x["estado"] for x in salida]
                total.update(estados)
                print(n, inicio, c, estados, salida[0]["intervalo_perdida"])
                for i in range(4):
                    for j in range(i):
                        lo,hi = ev.intervalo([x["margen"] for x in filas[i]],
                                             [x["margen"] for x in filas[j]],n)
                        anchos.append((hi-lo)/2)
        print(n, dict(total), "semiancho mediano MXN", round(median(anchos),2))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        medir()
    else:
        resumen(sys.argv[1])
