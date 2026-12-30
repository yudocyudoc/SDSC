"""Mecanismos optativos, no estimaciones empíricas de comportamiento."""
from math import isfinite

TAREAS = ("limpieza", "reposicion", "administracion", "mantenimiento")

def validar(p):
    if set(p) != {"lote", "orientacion", "tareas", "justicia"}:
        raise ValueError("operacion requiere lote, orientacion, tareas y justicia")
    l, o, t = p["lote"], p["orientacion"], p["tareas"]
    def rango(x, a, b):
        return type(x) in (int,float) and isfinite(x) and a <= x <= b
    j=p["justicia"]
    if set(j)!={"visibilidad","penalizacion_min"} or not rango(j["visibilidad"],0,1) or not rango(j["penalizacion_min"],0,5):
        raise ValueError("justicia inválida")
    if set(l) != {"activo","anuncio","precio","tazas","gramos_taza","trabajo_s","coccion_s","vida_min","reponer","inicio","fin","sustitucion","servir_s","costo_dia"} or type(l["activo"]) is not bool or l["anuncio"] not in ("puerta","caja"):
        raise ValueError("lote inválido")
    for k,a,b in (("precio",1,200),("tazas",1,30),("gramos_taza",5,40),("trabajo_s",1,300),("coccion_s",30,900),("vida_min",5,180),("reponer",0,l["tazas"]-1),("inicio",0,23),("fin",1,24),("sustitucion",0,1),("servir_s",1,60),("costo_dia",0,1000)):
        if not rango(l[k],a,b): raise ValueError(k)
    if l["inicio"] >= l["fin"] or type(l["tazas"]) is not int: raise ValueError("horario o tamaño de lote")
    if set(o) != {"activo","puesto","inicio","fin","trabajo_s","ahorro_s","alivio_percibido_min"} or type(o["activo"]) is not bool or o["puesto"] not in ("caja","barra"):
        raise ValueError("orientacion inválida")
    for k,a,b in (("inicio",0,23),("fin",1,24),("trabajo_s",1,120),("ahorro_s",0,60),("alivio_percibido_min",0,5)):
        if not rango(o[k],a,b): raise ValueError(k)
    if o["inicio"] >= o["fin"]: raise ValueError("horario de orientación")
    if set(t) != {"minutos_dia","bloque_s","politica","proteger_desde","ventanas"} or set(t["minutos_dia"]) != set(TAREAS) or t["politica"] not in ("ocio","protegida"):
        raise ValueError("tareas inválidas")
    if set(t["ventanas"])!=set(TAREAS) or any(not isinstance(v,list) or len(v)!=2 or not rango(v[0],0,24) or not rango(v[1],0,24) or v[0]>=v[1] for v in t["ventanas"].values()):
        raise ValueError("ventanas de tareas inválidas")
    if not rango(t["bloque_s"],10,600) or not rango(t["proteger_desde"],0,24) or not all(rango(x,0,480) for x in t["minutos_dia"].values()):
        raise ValueError("duración de tareas inválida")

class Lote:
    def __init__(self,p):
        self.p=p
        self.porciones=[] # [caducidad, cantidad]
        self.ocupado=False
        self.producidas=self.vendidas=self.merma=self.iniciadas=0
        self.trabajo_s=0
    def expirar(self,t):
        while self.porciones and self.porciones[0][0] <= t:
            self.merma += self.porciones.pop(0)[1]
    def disponible(self,t):
        self.expirar(t)
        return sum(x[1] for x in self.porciones)
    def solicita(self,t):
        p=self.p
        return p["activo"] and p["inicio"]*3600 <= t < p["fin"]*3600 and not self.ocupado and self.disponible(t)<=p["reponer"]
    def iniciar(self):
        self.ocupado=True
        self.iniciadas+=self.p["tazas"]
        self.trabajo_s+=self.p["trabajo_s"]
    def listo(self,t):
        self.ocupado=False
        self.producidas+=self.p["tazas"]
        self.porciones.append([t+self.p["vida_min"]*60,self.p["tazas"]])
    def vender(self,t):
        assert self.disponible(t)>0
        self.porciones[0][1]-=1
        if not self.porciones[0][1]: self.porciones.pop(0)
        self.vendidas+=1
    def cierre(self):
        self.expirar(float("inf"))
        assert self.iniciadas==self.producidas==self.vendidas+self.merma

class Deuda:
    def __init__(self):
        self.pendiente=dict.fromkeys(TAREAS,0.)
    def abrir(self,p):
        self.inicial=self.pendiente.copy()
        self.entrada={k:60*v for k,v in p["minutos_dia"].items()}
        self.hecha=dict.fromkeys(TAREAS,0.)
        for k,v in self.entrada.items(): self.pendiente[k]+=v
    def tomar(self,puesto,dur,tt=0,ventanas=None):
        opciones=("administracion",) if puesto=="caja" else ("limpieza","reposicion","mantenimiento")
        if ventanas is not None:
            opciones=[k for k in opciones if ventanas[k][0]*3600<=tt<ventanas[k][1]*3600]
        if not opciones: return None
        k=max(opciones,key=self.pendiente.get)
        if ventanas is not None: dur=min(dur,ventanas[k][1]*3600-tt)
        s=min(dur,self.pendiente[k])
        if not s: return None
        self.pendiente[k]-=s
        self.hecha[k]+=s
        return k,s
    def comprobar(self):
        assert all(abs(self.inicial[k]+self.entrada[k]-self.hecha[k]-self.pendiente[k])<1e-6 for k in TAREAS)
