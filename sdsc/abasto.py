"""Inventario opcional: lotes por edad y posición de inventario.
Los días son supuestos sintéticos, no fechas de consumo seguro.
"""
from copy import deepcopy
from math import isfinite

BASE = dict(vida_leche_dias=5, vida_avena_dias=5, punto_factor=1., meta_factor=1., pan_factor=1.)
POLITICA = {"punto_factor", "meta_factor", "pan_factor"}
ESCENARIOS = ("historico", "posicion", "caducidad_corta", "caducidad_larga", "pan_ajustado", "pan_amplio")


def validar(p):
    if not isinstance(p, dict) or set(p)-set(BASE):
        raise ValueError("abasto: campos desconocidos")
    p = BASE | p
    for k in ("vida_leche_dias", "vida_avena_dias"):
        if type(p[k]) is not int or not 0 <= p[k] <= 90:
            raise ValueError(f"{k}: entero 0..90 (0 desactiva lotes)")
    for k in POLITICA:
        v = p[k]
        if type(v) not in (int, float) or not isfinite(v) or not .1 <= v <= 3:
            raise ValueError(f"{k}: factor 0.1..3")
    if p["meta_factor"] < p["punto_factor"]:
        raise ValueError("meta_factor debe ser >= punto_factor")
    return p


def parametros(cfg):
    return validar(cfg["abasto"]) if "abasto" in cfg else None


def politica(p, cambios):
    p = dict(p)
    for c in cambios:
        campos = set(c)-{"tipo","desde","hasta"}
        if not campos or campos-POLITICA:
            raise ValueError("abasto: solo se modifican factores de pedido")
        p.update({k:c[k] for k in campos})
    return validar(p)


class Lotes:
    """FEFO. Caducidad al abrir; asignación de consumo acumulado al cerrar.
    Equivalentemente consume FEFO en cada venta si no hay entregas intradía.
    """
    def __init__(self, vida, inicial, dia):
        self.vida = vida
        self.lotes = []
        self.recibir(dia, inicial)

    @property
    def total(self):
        return sum(q for _,q in self.lotes)

    def recibir(self, dia, q):
        if q > 0:
            self.lotes.append((dia+self.vida, float(q)))
            self.lotes.sort()

    def caducar(self, dia):
        q = sum(q for vence,q in self.lotes if vence <= dia)
        self.lotes = [(v,q) for v,q in self.lotes if v > dia]
        return q

    def consumir(self, q):
        if q < -1e-7 or q > self.total+1e-6:
            raise AssertionError("consumo fuera del saldo de lotes")
        q = max(0.,q)
        nuevos = []
        for v,s in self.lotes:
            toma = min(s,q)
            q -= toma
            if s > toma:
                nuevos.append((v,s-toma))
        self.lotes = nuevos


def pedir(saldo, pendiente, punto, meta):
    posicion = saldo+pendiente
    return max(0, round(meta-posicion)) if posicion < punto else 0


def variante(cfg, escenario):
    if escenario not in ESCENARIOS:
        raise ValueError("escenario de abasto desconocido")
    c = deepcopy(cfg)
    c.pop("abasto", None)
    if escenario != "historico":
        p = dict(BASE, vida_leche_dias=0, vida_avena_dias=0)
        if escenario.startswith("caducidad") or escenario.startswith("pan_"):
            vida = 2 if escenario == "caducidad_corta" else 5
            p.update(vida_leche_dias=vida, vida_avena_dias=vida)
        if escenario == "pan_ajustado":
            p["pan_factor"] = .85
        if escenario == "pan_amplio":
            p["pan_factor"] = 1.2
        c["abasto"] = p
    return c
