"""Factorial de carga y ritmo de caja. Una sola semilla, sin canal remoto."""
import json
from itertools import product
from pathlib import Path

from .mundo import simular


def ensayo(cfg):
    for demanda, demora in product((1, 2.4), (1, 1.65)):
        p = dict(cfg["local"], demanda=demanda, demora_caja=demora)
        r = simular(dict(cfg, local=p))
        grupos = r["visitas"]
        fila = [v for v in grupos if v["resultado"] not in ("sin_mesa","no_se_formo")]
        abandonos = sum(x["resultado"]=="abandono" for x in fila)
        yield dict(demanda=demanda, demora_caja=demora, grupos=len(grupos),
                   formados=len(fila), abandonos=abandonos,
                   abandono_pct=round(100*abandonos/len(fila),3) if fila else None,
                   sin_mesa=sum(v["resultado"]=="sin_mesa" for v in grupos),
                   no_se_formo=sum(v["resultado"]=="no_se_formo" for v in grupos),
                   refuerzos=sum(x["refuerzo"] for x in r["gestion"]))


if __name__ == "__main__":
    c = json.loads(Path("casos/cdmx-01.json").read_text(encoding="utf8"))
    print(json.dumps(list(ensayo(c)),indent=2))
