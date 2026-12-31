"""Operación opcional. Un visitante representa al responsable de una compra grupal."""
from math import exp, isfinite


def validar(p):
    for k, (lo, hi) in {
        "permanencia_solo": (1, 480), "permanencia_grupo": (1, 480),
        "limpieza": (0, 60), "sentarse": (0, 1), "acepta_llevar": (0, 1),
        "salario_hora": (0, 10000), "fijos_dia": (0, 100000),
        "costo_variable": (0, 1), "umbral_fila": (0, 100),
        "comision": (0, 1), "empaque": (0, 1000), "viaje": (1, 180),
        "demanda": (0.01, 10), "demora_caja": (0.1, 5), "delivery": (0, 1)
    }.items():
        if type(p.get(k)) not in (float, int) or not isfinite(p[k]) or not lo <= p[k] <= hi:
            raise ValueError(f"{k} fuera de rango")
    marketing = p.get("marketing", 0)
    if type(marketing) not in (float, int) or not 0 <= marketing <= 1 - p["comision"]:
        raise ValueError("marketing y comisión fuera de rango")
    m = p.get("mesas")
    if not isinstance(m, list) or len(m) > 200 or any(type(x) != int or not 1 <= x <= 12 for x in m):
        raise ValueError("mesas debe indicar las plazas de cada mesa")
    if type(p.get("adaptar")) != bool:
        raise ValueError("adaptar debe ser booleano")


class Local:
    def __init__(self, p, rng, n, tipos, cierre, *, grupos=(.59, .28, .09, .04)):
        validar(p)
        self.p = p
        self.cierre = cierre
        self.mesas = sorted(p["mesas"])
        self.libre = [0.] * len(self.mesas)
        self.fin = [0.] * len(self.mesas)
        self.ocupantes = [0] * len(self.mesas)
        self.fotos = []
        self.azar = rng.random((n, 5))
        self.grupos = rng.choice([1, 2, 3, 4], n, p=grupos)
        self.duracion = rng.normal(0, .5, n)
        self.tipos = tipos
        self.envios = []
        self.estancia = None

    def entrar(self, i, t, v):
        canal, sitio, alternativa, trabajo, _ = self.azar[i]
        remoto = canal < self.p["delivery"]
        g = int(self.grupos[i])
        v.update(grupo=g, canal="llevar", mesa=0, salida=None, motivo="paso", viaje_min=0.)
        if remoto:
            v.update(canal="delivery", motivo="remoto")
            return
        if sitio >= self.p["sentarse"]:
            return
        v["motivo"] = "social" if g > 1 else (
            "trabajo" if self.tipos[i] in (2, 3) and trabajo < .6 else "consumo")
        # Reserva al llegar, incluso mientras espera el pedido.
        for j, capacidad in enumerate(self.mesas):
            if capacidad >= g and self.libre[j] <= t:
                self.libre[j] = self.fin[j] = float("inf")
                self.ocupantes[j] = g
                v.update(canal="salon", mesa=j+1)
                return
        if alternativa >= self.p["acepta_llevar"]:
            v.update(resultado="sin_mesa", espera_min=0., canal="salon")

    def terminar(self, i, t, v):
        if v["canal"] == "delivery" and v["ticket"]:
            viaje = self.p["viaje"] * (.5 + self.azar[i, 4])
            self.envios.append((v["dia"], v["ticket"], v["llega"], t, t + viaje*60))
            v["viaje_min"] = viaje
        if not v["mesa"]:
            return
        j = v["mesa"] - 1
        minutos = 0.
        if v["ticket"] and self.estancia is not None:
            minutos = self.estancia[i]
        elif v["ticket"]:
            media = self.p["permanencia_grupo" if v["grupo"] > 1 else "permanencia_solo"]
            minutos = media * exp(self.duracion[i] - .125) * (2 if v["motivo"] == "trabajo" else 1)
        salida = max(t, min(self.cierre, v["llega"] + minutos*60))
        v["salida"] = self.fin[j] = salida
        self.libre[j] = salida + (self.p["limpieza"]*60 if v["ticket"] else 0)

    def foto(self, fecha, t, fila, barra):
        ocupadas = [i for i, fin in enumerate(self.fin) if fin > t]
        self.fotos.append(dict(fecha=fecha, segundo=t, mesas=len(self.mesas),
            plazas=sum(self.mesas), ocupadas=len(ocupadas),
            sentados=sum(self.ocupantes[i] for i in ocupadas),
            limpieza=int(sum(a <= t < b for a,b in zip(self.fin,self.libre))), fila=fila, barra=barra))

    def cierre_dia(self, fecha, turnos, lineas, visitas, refuerzo):
        ingresos = sum(x[4] for x in lineas)
        online = {x[1] for x in self.envios}
        ventas_app = sum(x[4] for x in lineas if x[1] in online)
        costo_app = ventas_app*(self.p["comision"] + self.p.get("marketing", 0)) + len(online)*self.p["empaque"]
        salarios = (sum((x["salio"]-x["ini"])*x.get("salario_hora", self.p["salario_hora"]) for x in turnos)/3600
                    if any("salario_hora" in x for x in turnos) else
                    sum(x["salio"]-x["ini"] for x in turnos)*self.p["salario_hora"]/3600)
        variable = ingresos*self.p["costo_variable"]
        fijo = self.p["fijos_dia"]
        return dict(fecha=fecha, ventas=ingresos, ventas_app=ventas_app, gastos_app=round(costo_app,2),
            nomina=round(salarios,2), variable=round(variable,2), fijo=fijo,
            margen=round(ingresos-variable-salarios-fijo-costo_app,2), refuerzo=int(refuerzo),
            **{k:sum(v["resultado"]==k for v in visitas) for k in ("sin_mesa","no_se_formo","abandono")})
