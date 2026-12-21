"""Resumen del evaluador. Usa verdad privada únicamente para contrastar el simulador."""
import csv
import gzip
import json
from pathlib import Path
from statistics import mean


def resumir(caso, raiz=Path(".")):
    d = raiz/"datos"/caso
    v = raiz/"verdad"/caso
    with gzip.open(v/"visitas.csv.gz", "rt", encoding="utf8") as f:
        visitas = list(csv.DictReader(f))
    with (d/"salon.csv").open(encoding="utf8") as f:
        fotos = list(csv.DictReader(f))
    with (v/"gestion.csv").open(encoding="utf8") as f:
        gestion = list(csv.DictReader(f))
    resumen = {}
    for nombre, inicio, fin in [("total",0,24),("apertura",7,10),("medio_dia",10,14),
                                ("tarde",14,17),("cierre",17,20)]:
        tramo = [x for x in fotos if inicio <= int(x["hora"][:2]) < fin]
        resumen[nombre] = {
            "fotos":len(tramo),
            "mesas_pct":round(100*sum(int(x["ocupadas"]) for x in tramo)/sum(int(x["mesas"]) for x in tramo),2),
            "plazas_pct":round(100*sum(int(x["sentados"]) for x in tramo)/sum(int(x["plazas"]) for x in tramo),2),
        }
    return dict(ocupacion=resumen, espera_media_min={
        c:round(mean(float(x["espera_min"]) for x in visitas if x["ticket"] and x["canal"]==c),2)
        for c in ("llevar","salon")
    }, grupos={k:sum(x["resultado"]==k for x in visitas) for k in
               ("compro","sin_mesa","no_se_formo","abandono","sin_producto")},
        refuerzos=sum(int(x["refuerzo"]) for x in gestion))


if __name__ == "__main__":
    print(json.dumps({k:resumir(k) for k in ("cdmx-01","cdmx-02")}, indent=2))
