"""Hipótesis opcionales de condición operativa reversible, sin estimación local.

El estado normalizado no es masa de sarro ni una probabilidad de avería.
La dirección del vínculo extracción/limpieza tiene antecedentes; las escalas
y el efecto económico son sensibilidades explícitas.
"""
from copy import deepcopy
from math import expm1, isfinite

BASE = dict(carga_inicial=0., extracciones_escala=2500.,
            minutos_mantenimiento_escala=180., demora_max=0.,
            perdida_calidad_max=0.)
ESCENARIOS = ("historico", "sin_efecto", "solo_tiempo", "solo_calidad",
              "ambos", "acumulacion_lenta")


def parametros(cfg):
    if "deterioro" not in cfg:
        return None
    p = cfg["deterioro"]
    if not isinstance(p, dict) or set(p) - set(BASE) or "operacion" not in cfg:
        raise ValueError("deterioro requiere operación y parámetros conocidos")
    r = BASE | p
    for k, lo, hi in (("carga_inicial",0,1), ("extracciones_escala",1,1e7),
                      ("minutos_mantenimiento_escala",1,1e6),
                      ("demora_max",0,3), ("perdida_calidad_max",0,1)):
        v = r[k]
        if type(v) not in (int,float) or not isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"deterioro.{k}: fuera de rango")
    return r


class Condicion:
    def __init__(self, p, estaciones):
        if type(estaciones) is not int or estaciones < 1:
            raise ValueError("deterioro requiere al menos una estación instalada")
        self.p, self.estaciones = p, estaciones
        self.carga = p["carga_inicial"]

    def extra_s(self, ocupacion_s):
        return ocupacion_s * self.p["demora_max"] * self.carga

    def factor_calidad(self, usa_espresso):
        return 1-self.p["perdida_calidad_max"]*self.carga if usa_espresso else 1.

    def cerrar(self, extracciones, mantenimiento_s):
        """Actualizar al cierre: el nivel de apertura determina todo el día."""
        assert extracciones >= 0 and mantenimiento_s >= 0
        anterior = self.carga
        inc = (1-anterior)*(-expm1(-extracciones/(self.estaciones*self.p["extracciones_escala"])))
        recupera = (anterior+inc)*(-expm1(-mantenimiento_s/(60*self.estaciones*self.p["minutos_mantenimiento_escala"])))
        self.carga = min(1., max(0., anterior+inc-recupera))
        assert abs(anterior+inc-recupera-self.carga) < 1e-12
        return dict(carga_inicio=anterior, incremento=inc, recuperacion=recupera,
                    carga_fin=self.carga, extracciones=extracciones,
                    mantenimiento_s=mantenimiento_s)


def variante(cfg, escenario):
    if escenario not in ESCENARIOS:
        raise ValueError(f"Escenario desconocido: {escenario}")
    c = deepcopy(cfg)
    if escenario != "historico":
        p = c.setdefault("deterioro", {})
        p.update(demora_max=0., perdida_calidad_max=0.)
        if escenario in ("solo_tiempo","ambos","acumulacion_lenta"):
            p["demora_max"] = .5
        if escenario in ("solo_calidad","ambos","acumulacion_lenta"):
            p["perdida_calidad_max"] = .25
        if escenario == "acumulacion_lenta":
            p["extracciones_escala"] = 7500.
            p["minutos_mantenimiento_escala"] = 540.
    parametros(c)
    return c
