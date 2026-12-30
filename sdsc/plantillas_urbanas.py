"""Contraste 61. Dos personas de 8h vs cuatro de 4h, misma cobertura nominal.
No usa datos de Buffalo ni selecciona el resultado deseado.
"""
import copy
import json
from collections import Counter
from datetime import date
from pathlib import Path

from .mundo import simular
from .aprendizaje import TAREAS

RAIZ = Path(__file__).resolve().parents[1]
DESDE = "2025-01-01"


def comparar_config(cfg, hasta="2025-03-31"):
    """Devuelve dos historias desde la misma configuración y semilla."""
    a = copy.deepcopy(cfg)
    b = copy.deepcopy(cfg)
    a["fin"] = b["fin"] = hasta
    # Se preservan el resto de plazas, descansos, menú, demanda, clima e incidentes.
    nuevos = []
    for i, (ini, fin) in enumerate([(7,11),(7,11),(11,15),(11,15)], 1):
        nombre = f"PT{i}"
        nuevos.append(dict(persona=nombre, puesto="barra", inicio=ini, fin=fin,
                           ritmo=1.12, salario_hora=66))
        b["aprendizaje"].setdefault("experiencia_inicial", {})[nombre] = dict.fromkeys(TAREAS, 20)
    b["cambios"].append(dict(tipo="plantilla", desde=DESDE, quitar=["E02","E03"], agregar=nuevos))
    return a, b


def resumen(r, desde=DESDE):
    g = [x for x in r["gestion"] if x["fecha"] >= desde]
    v = [x for x in r["visitas"] if x["dia"] >= desde]
    w = sorted(x["espera_min"] for x in v if x["resultado"] == "compro")
    return dict(dias=len(g), resultados=dict(Counter(x["resultado"] for x in v)),
                ventas=round(sum(x["ventas"] for x in g),2),
                nomina=round(sum(x["nomina"] for x in g),2),
                margen_operativo=round(sum(x["margen"] for x in g),2),
                espera_p90=round(w[int(.9*(len(w)-1))],2) if w else None)


def main():
    cfg=json.loads((RAIZ/"casos/urbano-reforma.json").read_text(encoding="utf-8"))
    a,b=comparar_config(cfg)
    r,s=simular(a),simular(b)
    # Ningún futuro altera el pasado.
    for k, campo in (("visitas","dia"),("dias","fecha"),("gestion","fecha")):
        assert [x for x in r[k] if x[campo]<DESDE] == [x for x in s[k] if x[campo]<DESDE], k
    print(json.dumps({"control":resumen(r),"medio_tiempo":resumen(s),
                      "alcance":"una semilla, hipótesis de ritmos y salarios; no conclusión comercial"},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
