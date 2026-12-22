"""Contraste de diseños de observación sobre un mismo historial virtual."""
import json
from pathlib import Path
from statistics import mean
from .registros import generar, registrar


def medir(cfg):
    _, mundo = generar(cfg)
    visitas = [x for x in mundo["visitas"] if x["canal"] != "delivery"]
    objetivo = mean(bool(x["ticket"]) for x in visitas)
    dias = [x["fecha"] for x in mundo["dias"]]
    filas = []
    for a,b in [(8,10),(12,14),(17,19),(7,20)]:
        p = dict(cfg["barrio"], desde=a,hasta=b)
        muestra = registrar(dict(cfg,barrio=p),mundo)["muestra"]
        for n in (3,7,28,182):
            m = [x for x in muestra if x["fecha"] in dias[:n]]
            tasa = mean(x["pago_observado"] for x in m)
            filas.append(dict(desde=a,hasta=b,dias=n,grupos=len(m),
                conversion_pct=round(100*tasa,2),diferencia_pp=round(100*(tasa-objetivo),2)))
    return dict(semilla=cfg["semilla"], universo_grupos=len(visitas),
                conversion_pct=round(100*objetivo,2),muestras=filas)


if __name__=="__main__":
    print(json.dumps(medir(json.loads(Path("casos/barrio-01.json").read_text(encoding="utf-8"))),indent=2))
