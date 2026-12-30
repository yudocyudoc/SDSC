"""Experiencia simulada por persona y tarea. Nunca asigna niveles laborales."""
from collections import defaultdict
from datetime import date
from math import exp, isfinite
from statistics import median

TAREAS = ("cobro", "espresso", "leche", "otras_bebidas", "alimentos")


def tarea(articulo, bebidas):
    if articulo not in bebidas:
        return "alimentos"
    if articulo in ("espresso", "americano"):
        return "espresso"
    if articulo in ("latte", "capuchino", "latte_avena", "latte_frio", "cortado"):
        return "leche"
    return "otras_bebidas"


class Equipo:
    def __init__(self, cfg):
        p = cfg["aprendizaje"]
        if set(p) - {"altas", "tutorias", "escala", "demora", "olvido", "experiencia_inicial"}:
            raise ValueError("Parámetro desconocido")
        self.escala = p.get("escala", 180)
        self.demora = p.get("demora", .30)
        self.olvido = p.get("olvido", .002)
        if (not all(isfinite(n) for n in (self.escala, self.demora, self.olvido))
                or self.escala <= 0 or not 0 <= self.demora <= 2 or not 0 <= self.olvido <= 1):
            raise ValueError("Curva de aprendizaje inválida")
        self.altas = sorted(p.get("altas", []), key=lambda x: x["fecha"])
        self.tutorias = p.get("tutorias", [])
        self.nuevos = {"__extra__"}
        ids = {t["persona"] for t in cfg["turnos"]}
        self.puestos = {i:i for i in ids}
        self.base = {}
        # Identidades futuras también se admiten: su experiencia sólo entra al trabajar.
        for nombre, tareas in p.get("experiencia_inicial", {}).items():
            if not isinstance(nombre, str) or not nombre.strip() or not isinstance(tareas, dict):
                raise ValueError("Experiencia inicial inválida")
            for k, v in tareas.items():
                if k not in TAREAS or type(v) not in (int, float) or not isfinite(v) or v < 0:
                    raise ValueError("Experiencia inicial inválida")
                self.base[nombre, k] = v
        cambios = set()
        for a in self.altas:
            nombre = a["persona"]
            clave = a["fecha"], a["plaza"]
            date.fromisoformat(a["fecha"])
            if (a["plaza"] not in ids or not isinstance(nombre, str) or not nombre.strip()
                    or nombre in ids | self.nuevos | {"apoyo", "suplente", "APP"}
                    or clave in cambios or a["fecha"] < cfg["inicio"]):
                raise ValueError("Alta inválida o identidad reutilizada")
            cambios.add(clave)
            self.nuevos.add(nombre)
            for k, v in a.get("experiencia", {}).items():
                if k not in TAREAS or not isfinite(v) or v < 0:
                    raise ValueError("Experiencia previa inválida")
                self.base[nombre, k] = v
        reservados = set()
        for t in self.tutorias:
            date.fromisoformat(t["fecha"])
            par = {t["tutor"], t["aprendiz"]}
            if (len(par) != 2 or not par <= ids | self.nuevos or t["tarea"] not in TAREAS
                    or type(t["minutos"]) is not int or not 1 <= t["minutos"] <= 60
                    or any((t["fecha"], i) in reservados for i in par)):
                raise ValueError("Tutoría inválida o simultánea")
            reservados.update((t["fecha"], i) for i in par)
        self.experiencia = {}
        self.ultimo = {}
        self.historial = []
        self.sesiones = []

    def abrir(self, fecha, turnos):
        self.fecha = fecha
        self.dia = date.fromisoformat(fecha).toordinal()
        self.muestras = defaultdict(list)
        self.agenda = []
        for a in self.altas:
            if a["fecha"] == fecha:
                self.puestos[a["plaza"]] = a["persona"]
        for x in turnos:
            titular = self.puestos.get(x["persona"], x["persona"])
            if titular != x["persona"]:
                x.update(persona=titular, ritmo=1.)
        presentes = {x["persona"]: x for x in turnos}
        for t in self.tutorias:
            if t["fecha"] != fecha:
                continue
            a, b = (presentes.get(t[k]) for k in ("tutor", "aprendiz"))
            # Bloque pagado al inicio. No se interrumpe un servicio ya iniciado.
            posible = bool(a and b and max(a["ini"], b["ini"]) + 60*t["minutos"] < min(a["fin"], b["fin"]))
            registro = dict(t, realizada=False)
            self.sesiones.append(registro)
            if posible:
                self.agenda.append((max(a["ini"], b["ini"]), (a, b, registro)))

    def valor(self, clave):
        if clave not in self.experiencia:
            self.experiencia[clave] = self.base.get(clave, 0 if clave[0] in self.nuevos else 5*self.escala)
        dias = max(0, self.dia - self.ultimo.get(clave, self.dia) - 1)
        return self.experiencia[clave] * (1-self.olvido)**dias

    def factor(self, x, k):
        return 1 + self.demora * exp(-self.valor((x["persona"], k))/self.escala)

    def practicar(self, persona, k, repeticiones=1, segundos=None):
        clave = persona, k
        self.experiencia[clave] = self.valor(clave) + repeticiones
        self.ultimo[clave] = self.dia
        if segundos is not None:
            self.muestras[clave].append(segundos)

    def cerrar(self):
        for (persona, k), tiempos in self.muestras.items():
            self.historial.append(dict(fecha=self.fecha, persona=persona, tarea=k,
                operaciones=len(tiempos), mediana_s=round(median(tiempos), 1)))
