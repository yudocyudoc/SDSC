"""Alternativas de servicio; los valores históricos siguen siendo el default.

Santa Fe: Buzali et al. (2024), DOI 10.46254/SA05.20240042, sección 4.1.
La distribución de caja se expresa en segundos. El resto son sensibilidades.
"""
from copy import deepcopy
from math import erf, exp, isfinite, log, sqrt

TAREAS = ("cobro", "espresso", "leche", "otras_bebidas", "alimentos")
SANTA_FE_S = (22.68, 61.8, 190.86)
BASE_SIGMA = .28
BASE = dict(caja_ley="lognormal", caja_mediana_s=52, caja_triangulo_s=SANTA_FE_S,
            sigma_barra=BASE_SIGMA, agrupar_iguales=True, segundo_factor=.55,
            estacion_s=45, factor_tarea={}, factor_persona_tarea={})


def _numero(x, lo, hi):
    return type(x) in (int, float) and isfinite(x) and lo <= x <= hi


def _factores(m):
    if not isinstance(m, dict) or set(m) - set(TAREAS) or not all(
            _numero(v, .1, 10) for v in m.values()):
        raise ValueError("servicio: factores por tarea inválidos")


def parametros(cfg):
    p = cfg.get("servicio", {})
    if not isinstance(p, dict) or set(p) - set(BASE):
        raise ValueError("servicio: clave desconocida o inválida")
    r = deepcopy(BASE)
    r.update(deepcopy(p))
    if r["caja_ley"] not in ("lognormal", "triangular") or type(r["agrupar_iguales"]) is not bool:
        raise ValueError("servicio: ley o agrupamiento inválido")
    for k, lo, hi in (("caja_mediana_s", 1, 600), ("sigma_barra", 0, 2),
                      ("segundo_factor", 0.05, 1), ("estacion_s", 1, 600)):
        if not _numero(r[k], lo, hi):
            raise ValueError(f"servicio.{k}: fuera de rango")
    t = r["caja_triangulo_s"]
    if not isinstance(t, (tuple, list)) or len(t) != 3 or not all(
            _numero(x, 1, 1200) for x in t) or not t[0] <= t[1] <= t[2] or t[0] >= t[2]:
        raise ValueError("servicio: triángulo inválido")
    _factores(r["factor_tarea"])
    m = r["factor_persona_tarea"]
    if not isinstance(m, dict) or any(not isinstance(k, str) or not k.strip() for k in m):
        raise ValueError("servicio: identidades inválidas")
    for v in m.values():
        _factores(v)
    return r


def triangular(u, t):
    a, m, b = t
    if u <= (m-a)/(b-a):
        return a + sqrt(u*(b-a)*(m-a))
    return b - sqrt((1-u)*(b-a)*(b-m))


def caja_base(p, ruido):
    """Transformar el mismo rango aleatorio histórico; no sortear otra vez."""
    if p["caja_ley"] == "lognormal":
        return p["caja_mediana_s"] * ruido
    u = .5 * (1 + erf(log(ruido)/(BASE_SIGMA*sqrt(2))))
    return triangular(u, p["caja_triangulo_s"])


def ruido_barra(p, ruido):
    sigma = p["sigma_barra"]
    if sigma == BASE_SIGMA:
        return ruido
    # Conservar E[ruido] histórico, para separar dispersión de velocidad media.
    return ruido ** (sigma/BASE_SIGMA) * exp((BASE_SIGMA**2-sigma**2)/2)


def factor(p, persona, tarea):
    return p["factor_tarea"].get(tarea, 1) * p["factor_persona_tarea"].get(persona, {}).get(tarea, 1)


ESCENARIOS = ("historico", "caja_santa_fe", "barra_variable", "sin_secuenciar",
              "estacion_lenta", "especializacion", "tareas_en_ocio")


def variante(cfg, escenario):
    if escenario not in ESCENARIOS:
        raise ValueError(f"Escenario desconocido: {escenario}")
    c = deepcopy(cfg)
    p = c.setdefault("servicio", {})
    if escenario == "caja_santa_fe":
        p.update(caja_ley="triangular", caja_triangulo_s=SANTA_FE_S)
    elif escenario == "barra_variable":
        p["sigma_barra"] = .55
    elif escenario == "sin_secuenciar":
        p["agrupar_iguales"] = False
    elif escenario == "estacion_lenta":
        p["estacion_s"] = 90
    elif escenario == "especializacion":
        # Dos perfiles de habilidad cruzada, no edades/credenciales inferidas.
        ids = sorted({t["persona"] for t in c["turnos"] if t["puesto"] == "barra"})
        p["factor_persona_tarea"] = {
            i: {"espresso": .8 if j % 2 == 0 else 1.25,
                "leche": 1.25 if j % 2 == 0 else .8}
            for j, i in enumerate(ids)}
    elif escenario == "tareas_en_ocio":
        if "operacion" not in c:
            raise ValueError("tareas_en_ocio requiere operación")
        c["operacion"]["tareas"]["politica"] = "ocio"
    parametros(c)
    return c
