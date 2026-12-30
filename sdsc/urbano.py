"""Contexto opcional de una cafetería ficticia en un entorno real.

Los datos meteorológicos son un archivo congelado de reanálisis; los perfiles
de clientes y todos los coeficientes de respuesta siguen siendo hipótesis.
"""
from datetime import date, timedelta
from functools import lru_cache
from math import isfinite
from pathlib import Path
import json
import re

import numpy as np

RAIZ = Path(__file__).resolve().parents[1] / "contexto"
PERFILES = ("reforma", "del-valle", "universitaria", "roma", "hospital")


def vector(p, nombre, minimo, maximo):
    x = p[nombre]
    if not isinstance(x, list) or len(x) != 4 or any(
        type(v) not in (int, float) or not isfinite(v) or not minimo <= v <= maximo for v in x
    ):
        raise ValueError(f"Vector urbano inválido: {nombre}")
    return np.array(x, dtype=float)


@lru_cache(maxsize=5)
def archivo(nombre):
    if nombre not in PERFILES:
        raise ValueError("Contexto meteorológico desconocido")
    d = json.loads((RAIZ / f"{nombre}.json").read_text(encoding="utf-8"))
    a = d["daily"]
    tiempos, lluvia, temp = a["time"], a["precipitation_sum"], a["temperature_2m_max"]
    if not len(tiempos) == len(lluvia) == len(temp) or len(set(tiempos)) != len(tiempos):
        raise ValueError("Serie meteorológica inconsistente")
    valores = {}
    for f, l, t in zip(tiempos, lluvia, temp):
        dia = date.fromisoformat(f)
        if any(type(v) not in (int, float) or not isfinite(v) for v in (l, t)) or l < 0:
            raise ValueError(f"Clima ausente o inválido: {f}")
        valores[dia] = (float(l), float(t))
    return d, valores


def validar(cfg, calentamiento):
    p = cfg["urbano"]
    if not re.fullmatch(r"[0-9]{5}", p["cp"]):
        raise ValueError("El CP debe conservar sus cinco dígitos")
    for k, lo, hi in (
        ("mezcla", 0, 1), ("hora", 7, 20), ("dispersion", .1, 5),
        ("paciencia", .1, 3), ("precio", .1, 4), ("lluvia", 0, .15),
        ("tarde", 0, 1), ("preferencia_festivo", -5, 2),
        ("semana_sabado", -5, 2), ("semana_domingo", -5, 2)
    ):
        vector(p, k, lo, hi)
    if not np.isclose(sum(p["mezcla"]), 1):
        raise ValueError("La mezcla debe sumar uno")
    for k in ("sensibilidad_espera", "persistencia_habito"):
        if type(p[k]) not in (int, float) or not isfinite(p[k]) or not 0 <= p[k] <= 3:
            raise ValueError(k)
    for a, b in p.get("vacaciones_estudiante", []):
        if date.fromisoformat(a) > date.fromisoformat(b):
            raise ValueError("Periodo de vacaciones invertido")
    d, valores = archivo(p["zona"])
    a = date.fromisoformat(cfg["inicio"]) - timedelta(days=calentamiento)
    b = date.fromisoformat(cfg["fin"])
    if any(a + timedelta(days=i) not in valores for i in range((b-a).days+1)):
        raise ValueError("El horizonte (incluido calentamiento) excede el archivo climático; no se inventan días")
    return valores


def clima(p, f):
    return archivo(p["zona"])[1][f]


def calendario(f):
    # Festivos federales recurrentes y descanso operativo supuesto en Semana Santa 2024/25.
    return ((f.month, f.day) in {(1,1),(5,1),(9,16),(12,25)}
            or (f.month == 2 and f.weekday() == 0 and f.day <= 7)
            or (f.month == 3 and f.weekday() == 0 and 15 <= f.day <= 21)
            or (f.month == 11 and f.weekday() == 0 and 15 <= f.day <= 21)
            or f.isoformat() in {"2024-03-28","2024-03-29","2024-06-02","2024-10-01",
                                  "2025-04-17","2025-04-18"})


def publico(cfg):
    p = cfg["urbano"]
    d, _ = archivo(p["zona"])
    geografia = json.loads((RAIZ / f"{p['zona']}-osm.json").read_text(encoding="utf-8"))
    return {k:p[k] for k in ("zona","colonia","alcaldia","cp","referencia")} | {
        "geografia": geografia,
        "cafeteria_ficticia": True,
        "coordenadas_referencia": d["punto_solicitado"],
        "coordenadas_malla_clima": d["punto_devuelto"],
        "clima": {k:d[k] for k in ("url","tipo","licencia","zona","unidades")},
        "periodo_clima": [d["daily"]["time"][0],d["daily"]["time"][-1]]
    }
