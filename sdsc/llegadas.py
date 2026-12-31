"""Configuración opcional de llegadas; ninguna modifica los casos históricos.

Portland: distribución empírica de grupos entrantes, no de individuos, por
tipo de día (Broadway, Legg y Broadway, tabla 5, DOI 10.1111/gere.12253).
"""
from math import isfinite, isclose
from copy import deepcopy

GRUPOS_HIST = (.59, .28, .09, .04)
PORTLAND = {"laborable": (578, 84, 9), "fin_semana": (307, 91, 22)}
ESPEC = {
    "ganas_media_logit": (-4.35, -12., 4.),
    "ganas_sigma_logit": (1., 0., 4.),
    "hora_visita_sigma_h": (.42, 0., 3.),
    "hora_tarde_media_h": (17.9, 0., 24.),
    "hora_tarde_sigma_h": (.9, 0., 4.),
    "grupos_laborable": GRUPOS_HIST,
    "grupos_fin_semana": GRUPOS_HIST,
    "rafagas_conservar_horario": False,
}


def reparto_portland(tipo):
    uno, dos, tres_mas = PORTLAND[tipo]
    total = uno + dos + tres_mas
    # La fuente agrupa 3+. Conservar la proporción histórica 9:4
    # dentro de esa clase; no es una frecuencia observada.
    return (uno / total, dos / total, tres_mas / total * 9 / 13,
            tres_mas / total * 4 / 13)


def parametros(cfg):
    p = cfg.get("llegadas", {})
    if not isinstance(p, dict) or set(p) - set(ESPEC):
        raise ValueError("llegadas: parámetros desconocidos o inválidos")
    out = {}
    for k, spec in ESPEC.items():
        if isinstance(spec, bool):
            x = p.get(k, spec)
            if type(x) is not bool:
                raise ValueError(f"llegadas.{k}: se requiere booleano")
        elif k.startswith("grupos_"):
            x = p.get(k, spec)
            if not isinstance(x, (tuple, list)) or len(x) != 4 or any(
                    type(v) not in (int, float) or not isfinite(v) or not 0 <= v <= 1 for v in x
                    ) or not isclose(sum(x), 1., rel_tol=0., abs_tol=1e-10):
                raise ValueError(f"llegadas.{k}: cuatro probabilidades para tamaños 1 a 4")
            x = tuple(x)
        else:
            base, lo, hi = spec
            x = p.get(k, base)
            if type(x) not in (int, float) or not isfinite(x) or not lo <= x <= hi:
                raise ValueError(f"llegadas.{k}: fuera de rango")
        out[k] = x
    return out


def grupos(p, dia_semana):
    return p["grupos_fin_semana" if dia_semana >= 5 else "grupos_laborable"]


def limitar_rafagas(original, nuevo, abre, cierra):
    """No convertir un desplazamiento horario en una entrada/salida del universo elegible."""
    import numpy as np
    a = (original >= abre) & (original < cierra - 300)
    b = (nuevo >= abre) & (nuevo < cierra - 300)
    return np.where(a == b, nuevo, original)


ESCENARIOS = ("historico", "grupos_portland", "sin_rafagas", "rafagas_conservan_horario",
              "hora_concentrada", "hora_dispersa")


def variante(cfg, escenario):
    c = deepcopy(cfg)
    if escenario not in ESCENARIOS:
        raise ValueError(f"Escenario desconocido: {escenario}")
    p = c.setdefault("llegadas", {})
    if escenario == "grupos_portland":
        p.update(grupos_laborable=reparto_portland("laborable"),
                 grupos_fin_semana=reparto_portland("fin_semana"))
    elif escenario == "sin_rafagas":
        if "rafagas" in c.get("variacion", {}):
            c["variacion"]["rafagas"]["fraccion"] = 0.
    elif escenario == "rafagas_conservan_horario":
        p["rafagas_conservar_horario"] = True
    elif escenario == "hora_concentrada":
        p["hora_visita_sigma_h"] = .15
    elif escenario == "hora_dispersa":
        p["hora_visita_sigma_h"] = .85
    parametros(c)
    return c
