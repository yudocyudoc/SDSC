"""Variación opcional: días buenos y malos, ráfagas, gente que se muda, equipo que descansa y máquinas que fallan.

Sin la clave `variacion` el motor produce exactamente lo mismo que antes. Cada mecanismo tiene su propio
número de uso, así que encender uno no altera el azar de los demás.
"""
from collections import deque
from math import exp, isfinite, log
from zlib import crc32

import numpy as np

# Capa a la que pertenece cada uso del azar. Cambiar una semilla de capa deja quietas las otras.
CAPAS = {"clima": {1}, "demanda": {2, 30, 31, 41, 42, 65, 66, 73, 74, 80, 81, 82}, "clientes": {83, 87, 88, 89},
         "equipo": {3, 84}, "operacion": {4, 67, 85, 86}}
CAMPOS = {
    "dia": {"sigma": (0, 1), "memoria": (0, .99)},
    "franja": {"sigma": (0, 1), "minutos": (5, 120)},
    "rafagas": {"fraccion": (0, 1), "cada_min": (2, 240), "ancho_s": (1, 600)},
    "clientes": {"rotacion_mes": (0, 1)},
    "equipo": {"ritmo_dia": (0, .5), "prisa": (0, .5), "cola_prisa": (1, 50), "fatiga": (0, 1), "pausa_min": (0, 60),
               "enfermedad": (0, .1), "dias_enfermo": (1, 7), "descanso_semanal": (0, 1)},
    "fallas": {"por_mes": (0, 30), "mediana_min": (1, 1440), "dispersion": (0, 3)},
    "rehacer": {"prob": (0, .5)},
    "lote": {"merma_max": (0, 1), "dias": (1, 28)},
}


class Semillas(int):
    """La semilla general, más una propia para cada capa que se quiera variar por separado."""
    def __new__(cls, base, capas):
        if set(capas) - (set(CAPAS) | {"poblacion", "registro"}) or any(type(v) is not int or v < 0 for v in capas.values()):
            raise ValueError(f"semillas admite enteros en {sorted(set(CAPAS) | {'poblacion', 'registro'})}")
        x = super().__new__(cls, base)
        x.capas = dict(capas)
        return x

    def para(self, dia, uso):
        if dia == -999:
            capa = "poblacion"
        elif uso >= 100:
            capa = "registro"
        else:
            capa = next((k for k, v in CAPAS.items() if uso in v), None)
        return self.capas.get(capa, int(self))


def validar(p):
    if not isinstance(p, dict) or set(p) - set(CAMPOS) - {"fechas"}:
        raise ValueError("variacion: mecanismo desconocido")
    for k, campos in p.items():
        if k == "fechas":
            if any(type(v) not in (int, float) or not .05 <= v <= 5 or len(f) != 5 for f, v in campos.items()):
                raise ValueError("fechas requiere MM-DD: factor")
        elif set(campos) != set(CAMPOS[k]) or any(type(v) not in (int, float) or not isfinite(v) or
                not CAMPOS[k][c][0] <= v <= CAMPOS[k][c][1] for c, v in campos.items()):
            raise ValueError(f"variacion.{k} inválida")


class Dias:
    """Ánimo del barrio: un factor común a todos, que se parece al de ayer, y otro por franja del día."""
    def __init__(self, p):
        self.p, self.x = p, None

    def efecto(self, azar, semilla, d, fecha, llega, abre, cierra):
        """Suma en la escala logit y horas de llegada, ambas por persona."""
        p, u = self.p, 0.
        if "dia" in p:
            q = p["dia"]
            z = azar(semilla, d, 80).normal()
            self.x = z if self.x is None else q["memoria"] * self.x + (1 - q["memoria"] ** 2) ** .5 * z
            u += q["sigma"] * self.x - q["sigma"] ** 2 / 2
        if "franja" in p:
            q = p["franja"]
            f = azar(semilla, d, 81).normal(-q["sigma"] ** 2 / 2, q["sigma"], int(1440 / q["minutos"]) + 1)
            u = u + f[np.clip(llega // (60 * q["minutos"]), 0, len(f) - 1).astype(int)]
        if fecha.isoformat()[5:] in p.get("fechas", {}):
            u = u + log(p["fechas"][fecha.isoformat()[5:]])
        if "rafagas" in p:
            q, r = p["rafagas"], azar(semilla, d, 82)
            hitos = np.sort(r.uniform(abre, cierra, max(1, r.poisson((cierra - abre) / 60 / q["cada_min"]))))
            junto, atraso = r.random(len(llega)) < q["fraccion"], r.exponential(q["ancho_s"], len(llega))
            cual = np.abs(hitos[None, :] - llega[:, None]).argmin(1)
            cerca = np.abs(hitos[cual] - llega) < 60 * q["cada_min"]
            llega = np.where(junto & cerca, hitos[cual] + atraso, llega)
        return u, llega


def mudar(P, nuevos, quien, generacion, n, compras28=()):
    """Reemplaza a quien se fue por alguien con otros gustos y sin hábito. Los vínculos son del lugar."""
    for k in P:
        if k not in ("vinculos", "id"):
            P[k][quien] = nuevos[k][quien]
    P["habito"][quien], P["memoria"][quien], P["calidad"][quien] = 0., nuevos["memoria"][quien], 1.
    P["id"][quien] = quien + generacion * n
    # Las visitas de quien ocupaba esta posición del barrio no son del recién llegado.
    for compras in compras28:
        compras[quien] = False


def _persona(semilla, d, persona, azar):
    base = semilla.para(d, 84) if isinstance(semilla, Semillas) else semilla
    return np.random.default_rng([base, d + 1000, 84, crc32(persona.encode())])


def descansar(plan, plan_domingo, fecha):
    """Quien trabaja entre semana y también el domingo descansa un día fijo; lo cubre un relevo."""
    ambos = {t["persona"] for t in plan} & {t["persona"] for t in plan_domingo}
    return [dict(t, persona="R" + t["persona"][1:], ritmo=t.get("ritmo", 1.) * 1.1)
            if t["persona"] in ambos and crc32(t["persona"].encode()) % 5 == fecha.weekday() else t for t in plan]


def enfermo(p, semilla, d, persona, azar):
    """Sin estado: alguien falta hoy si enfermó en alguno de los días anteriores y todavía le dura."""
    for k in range(7):
        r = _persona(semilla, d - k, persona, azar)
        if r.random() < p["enfermedad"] and r.geometric(1 / p["dias_enfermo"]) > k:
            return True
    return False


def ritmo_del_dia(p, semilla, d, persona, azar):
    r = _persona(semilla, d, persona, azar)
    r.random(2)
    return exp(r.normal(-p["ritmo_dia"] ** 2 / 2, p["ritmo_dia"]))


def esfuerzo(p, x, tt, pendientes, dur):
    """La cola apura; llevar rato sin parar cansa. `carga` es la fracción ocupada de la última hora, aproximada."""
    libre = max(0., tt - x.get("termina", x["ini"]))
    carga = x.get("carga", 0.) * exp(-libre / 3600)
    dur *= (1 - p["prisa"] * min(1., pendientes / p["cola_prisa"])) * (1 + p["fatiga"] * carga)
    x["carga"], x["termina"] = 1 - (1 - carga) * exp(-dur / 3600), tt + dur
    return dur


def pausas(p, turnos):
    """Media hora por turno continuo de seis horas o más, hacia la mitad."""
    return [(x["ini"] + .45 * (x["fin"] - x["ini"]), x) for x in turnos if p["pausa_min"] and x["fin"] - x["ini"] >= 6 * 3600]


def fallas(p, azar, semilla, d, abre, cierra):
    r = azar(semilla, d, 85)
    return [(float(r.uniform(abre, cierra)), 60 * p["mediana_min"] * exp(p["dispersion"] * r.normal()))
            for _ in range(r.poisson(p["por_mes"] / 30))]


class AjusteLote:
    """El encargado mira la merma reciente: primero hace menos tazas; si no basta, deja de ofrecerlo 4 semanas, luego 8, 16…"""
    def __init__(self, p):
        self.p, self.h, self.menos, self.hasta, self.veces = p, deque(maxlen=int(p["dias"])), 0, -10**6, 0

    def aplicar(self, lote, d, lunes):
        hechas, merma = sum(x[0] for x in self.h), sum(x[1] for x in self.h)
        if lunes and d >= self.hasta and len(self.h) == self.h.maxlen and hechas:
            if merma / hechas > self.p["merma_max"]:
                if lote["tazas"] - self.menos > 2:
                    self.menos += 1
                else:
                    self.hasta, self.menos, self.veces = d + 28 * 2 ** self.veces, 0, self.veces + 1
                self.h.clear()
            elif merma / hechas < self.p["merma_max"] / 3 and self.menos:
                self.menos -= 1
        lote["tazas"] = max(1, lote["tazas"] - self.menos)
        lote["reponer"] = min(lote["reponer"], lote["tazas"] - 1)
        lote["activo"] = lote["activo"] and d >= self.hasta
