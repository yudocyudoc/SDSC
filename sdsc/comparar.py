"""Comparación pareada de escenarios; ejecutar del lado del evaluador."""
import argparse
import json
from pathlib import Path

from .mundo import simular


def comparar(cfg, semillas, desde, proporcion):
    if not cfg["inicio"] < desde <= cfg["fin"] or cfg["local"]["delivery"] or cfg["cambios"]:
        raise ValueError("se requiere un control limpio y un corte interior")
    salida = []
    for semilla in semillas:
        brazos = []
        for cambios in ([], [dict(tipo="local", desde=desde, delivery=proporcion)]):
            r = simular(dict(cfg, semilla=semilla, cambios=cambios))
            filas = [x for x in r["gestion"] if x["fecha"] >= desde]
            previo = [x for x in r["gestion"] if x["fecha"] < desde]
            if brazos and previo != historial:
                raise AssertionError("la intervención alteró el pasado")
            historial = previo
            totales = {k: round(sum(x[k] for x in filas), 2) for k in filas[0] if k != "fecha"}
            totales["envios"] = len(r["envios"])
            brazos.append(totales)
        a, b = brazos
        salida.append(dict(semilla=semilla, control=a, delivery=b,
                           diferencia={k:round(b[k]-a[k],2) for k in a}))
    return salida


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--control", type=Path, default=Path("casos/caso-02.json"))
    p.add_argument("--semillas", type=int, nargs="+", default=[20270104,20270105,20270106])
    p.add_argument("--desde", default="2027-04-05")
    p.add_argument("--proporcion", type=float, default=.2)
    args = p.parse_args()
    cfg = json.loads(args.control.read_text(encoding="utf8"))
    print(json.dumps(comparar(cfg,args.semillas,args.desde,args.proporcion),indent=2))
