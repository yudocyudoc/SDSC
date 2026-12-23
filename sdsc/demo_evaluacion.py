"""Ejecutar con python -m sdsc.demo_evaluacion. Solo negocios públicos de desarrollo."""
import json
import random
from pathlib import Path

from .evaluar_personal import DIAS, REPETICIONES, ensayo, simular_opciones, calificar


def ejecutar(nombre, lenta=False):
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
    rng = random.Random(101)
    panel = [[rng.getrandbits(63) for _ in range(DIAS)] for _ in range(REPETICIONES)]
    filas = simular_opciones(c, panel, 4)
    for i in range(len(filas)):
        d = calificar(c, filas, i, "desconocido")
        print(nombre, i, d["estado"], d["perdida_mxn"], d["intervalo_perdida"], flush=True)
    diario = [dict(tabla=k, inicio="2027-01-25", fin="2027-01-26", desde=8, hasta=11)
              for k in ("cronometro", "pico")]
    diario.append(dict(accion="observar", desde="2027-01-25", hasta="2027-01-26", dias=2))
    prueba = simular_opciones(c, panel, 4, (0, diario))[0]
    assert all(abs(x["margen"]-y["margen"]-300)<.001 for x,y in zip(filas[0],prueba))
    print("OK recorrido")


if __name__ == "__main__":
    ejecutar("barrio-pagos")
    ejecutar("barrio-01", lenta=True)
