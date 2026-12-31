"""Diagnóstico público (no ciego), cuatro semanas de Roma y Reforma."""
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

from sdsc.servicio import ESCENARIOS, variante
from sdsc.mundo import simular
from sdsc.operacion import TAREAS


def run(z):
    zona, e = z
    c = variante(json.loads(Path(f"casos/vivo-{zona}.json").read_text()), e)
    c.update(fin="2024-01-28", traza_servicio=True)
    r = simular(c)
    tareas = r["servicio_real"]
    dur = lambda t: t["fin_s"]-t["inicio_s"]
    caja = [dur(t) for t in tareas if t["tarea"]=="cobro"]
    barra = [t for t in tareas if t["tarea"] in ("espresso","leche","otras_bebidas","alimentos")]
    v = [x for x in r["visitas"] if x["canal"]!="delivery"]
    espera = [x["espera_min"] for x in v if x["resultado"]=="compro"]
    cuenta = Counter(x["resultado"] for x in v)
    horas = defaultdict(float)
    for _, _, puesto, a, b in r["turnos"]:
        horas[puesto] += (b-a)/3600
    directa = defaultdict(float)
    aux = defaultdict(float)
    for t in tareas:
        (aux if t["tarea"] in (*TAREAS, "formacion") else directa)[t["puesto"]] += dur(t)/3600
    q = lambda x,p: round(float(np.quantile(x,p)),2) if len(x) else None
    return dict(zona=zona, escenario=e, compras=cuenta["compro"], no_se_formo=cuenta["no_se_formo"],
        abandono=cuenta["abandono"], espera_p90_min=q(espera,.9),
        caja_p50_s=q(caja,.5), caja_p90_s=q(caja,.9),
        barra_segundos_por_unidad=round(sum(dur(t) for t in barra)/sum(t["unidades"] for t in barra),2),
        lotes_dobles=sum(t["unidades"]==2 for t in barra),
        horas_turnos={k:round(v,2) for k,v in horas.items()},
        horas_directas={k:round(v,2) for k,v in directa.items()},
        horas_auxiliares={k:round(v,2) for k,v in aux.items()},
        deuda_tareas_final_h=round(sum(r["operacion"][-1][f"{k}_pendiente_s"] for k in TAREAS)/3600,2))


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run,[(z,e) for z in ("roma","reforma") for e in ESCENARIOS]):
            print(json.dumps(r,ensure_ascii=False),flush=True)
