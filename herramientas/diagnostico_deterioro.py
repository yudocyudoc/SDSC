"""Contraste público: mantenimiento restringido febrero, restaurado marzo.
Control y tratamiento tienen el mismo pasado (incluido calentamiento).
"""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from copy import deepcopy
import numpy as np

from sdsc.deterioro import variante
from sdsc.mundo import simular


def configurar(zona, e, restringir):
    c = variante(json.loads(Path(f"casos/vivo-{zona}.json").read_text()),e)
    c.update(fin="2024-03-31",traza_servicio=True)
    # Ventana común más amplia en ambos brazos; no modificar el caso archivado.
    ventanas = c["operacion"]["tareas"]["ventanas"]
    ventanas["mantenimiento"] = [16,20]
    if restringir:
        cortas = deepcopy(ventanas)
        cortas["mantenimiento"] = [19.95,20]
        c["cambios"].append(dict(tipo="operacion",desde="2024-02-01",hasta="2024-02-29",
                                tareas={"ventanas":cortas}))
    return c


def run(args):
    zona,e,restringir = args
    c = configurar(zona,e,restringir)
    r = simular(c)
    # Huella del prefijo que no debe depender de la intervención futura.
    prefijo = {k:[v for v in r[k] if v.get("fecha",v.get("dia","")) < "2024-02-01"]
               for k in ("visitas","condicion_real","operacion","servicio_real")}
    huella = hashlib.sha256(json.dumps(prefijo,sort_keys=True,default=lambda x: x.item()).encode()).hexdigest()
    meses=[]
    for m in ("2024-01","2024-02","2024-03"):
        dias = [x for x in r["condicion_real"] if x["fecha"].startswith(m)]
        compras = [v for v in r["visitas"] if v["dia"].startswith(m) and v["canal"]!="delivery" and v["resultado"]=="compro"]
        espera = [v["espera_min"] for v in compras]
        meses.append(dict(mes=m, carga_inicio=round(dias[0]["carga_inicio"],4),
            carga_fin=round(dias[-1]["carga_fin"],4),
            deuda_mantenimiento_h=round(dias[-1]["deuda_mantenimiento_s"]/3600,2),
            mantenimiento_h=round(sum(x["mantenimiento_s"] for x in dias)/3600,2),
            extracciones=int(sum(x["extracciones"] for x in dias)),
            extra_estacion_h=round(sum(x["extra_estacion_s"] for x in dias)/3600,2),
            calidad_espresso_media=round(float(np.mean([x["factor_calidad_espresso"] for x in dias])),4),
            compras=len(compras),espera_p90=round(float(np.quantile(espera,.9)),2)))
    return dict(zona=zona,escenario=e,restringir=restringir,huella_pre=huella,meses=meses)


if __name__=="__main__":
    ensayos=[(z,e,b) for z,es in (("roma",("sin_efecto","solo_tiempo","solo_calidad","ambos","acumulacion_lenta")),
                                 ("reforma",("sin_efecto","ambos"))) for e in es for b in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        resultados=[]
        for r in pool.map(run,ensayos):
            resultados.append(r)
            print(json.dumps(r,ensure_ascii=False),flush=True)
    for a,b in zip(resultados[::2],resultados[1::2]):
        assert a["huella_pre"]==b["huella_pre"], (a["zona"],a["escenario"])
