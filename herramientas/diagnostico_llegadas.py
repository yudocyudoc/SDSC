"""Diagnóstico público, no ciego: cuatro semanas de Roma con seis perfiles.
Ejecutar desde la raíz: python -m herramientas.diagnostico_llegadas.
"""
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from sdsc.llegadas import ESCENARIOS, variante
from sdsc.mundo import horario, simular


def dispersion(visitas, dias):
    """Pearson por grupos/día de semana y media hora, incluyendo ceros.
    No comparar directamente con un Fano sin el mismo protocolo.
    """
    conteo = Counter((v["dia"], int(v["llega"]//1800)) for v in visitas)
    celdas = defaultdict(list)
    for d in dias:
        a, b = horario(d)
        for t in range(a//1800, b//1800):
            celdas[d.weekday(), t].append(conteo[d.isoformat(), t])
    num, den = 0., 0
    for x in celdas.values():
        m = np.mean(x)
        if m > 0 and len(x) > 1:
            num += np.sum((np.array(x)-m)**2/m)
            den += len(x)-1
    return float(num/den) if den else None


def run(e):
    c = variante(json.loads(Path("casos/vivo-roma.json").read_text()), e)
    c["fin"] = "2024-01-28"
    r = simular(c)
    visi = [v for v in r["visitas"] if v["canal"] != "delivery"]
    inicio = date.fromisoformat(c["inicio"])
    dias = [inicio+timedelta(days=i) for i in range((date.fromisoformat(c["fin"])-inicio).days+1)]
    d = lambda v: date.fromisoformat(v["dia"]).weekday()
    grupos = Counter(v["grupo"] for v in visi)
    solo = lambda finde: 100*np.mean([v["grupo"]==1 for v in visi if (d(v)>=5)==finde])
    res = Counter(v["resultado"] for v in visi)
    return {
        "escenario": e, "grupos": len(visi), "personas": sum(v["grupo"] for v in visi),
        "solo_laborable_pct": round(float(solo(False)), 2), "solo_fin_semana_pct": round(float(solo(True)), 2),
        "distribucion_grupos": dict(sorted(grupos.items())), "dispersion_grupos_30min": round(dispersion(visi,dias),3),
        "compras_grupos": res["compro"], "sin_mesa": res["sin_mesa"],
        "no_se_formo": res["no_se_formo"], "abandono": res["abandono"]
    }


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run, ESCENARIOS):
            print(json.dumps(r, ensure_ascii=False), flush=True)
