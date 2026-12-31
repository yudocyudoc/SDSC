"""Conducta ante falta de producto. Parámetros hipotéticos, no tasas medidas."""
from copy import deepcopy
from math import isfinite

BASE = dict(ofrecer_alternativas=False, prob_acepta=.0, peso_retorno=.0,
            aprende=.35, olvido_mediana_dias=21., residuo_sustitucion=.25,
            precio_max_rel=1.2)
ESCENARIOS = ("historico","sin_efecto","solo_sustitucion","solo_memoria",
              "ambos","memoria_larga","sustitucion_baja")
# Opciones explícitas del menú rico; no equivalencia nutricional o alérgenos.
# Se trata de ofertas que el cliente acepta o rechaza, nunca cambios automáticos.
ALTERNATIVAS = {
    "espresso": ("americano",), "americano": ("espresso",),
    "capuchino": ("latte","cortado","latte_frio"),
    "latte": ("capuchino","cortado","latte_frio"),
    "latte_frio": ("latte","capuchino","cortado"),
    "cortado": ("capuchino","latte","latte_frio"),
    "cuernito_jamon": ("chapata",), "chapata": ("cuernito_jamon",),
}


def parametros(cfg):
    if "surtido" not in cfg:
        return None
    p=cfg["surtido"]
    if "barrio" not in cfg or not isinstance(p,dict) or set(p)-set(BASE):
        raise ValueError("surtido requiere perfil barrio y campos conocidos")
    p=BASE|p
    if type(p["ofrecer_alternativas"]) is not bool:
        raise ValueError("ofrecer_alternativas debe ser booleano")
    for k,lo,hi in (("prob_acepta",0,1),("peso_retorno",0,10),("aprende",0,1),
                    ("olvido_mediana_dias",1,365),("residuo_sustitucion",0,1),
                    ("precio_max_rel",1,3)):
        v=p[k]
        if type(v) not in (int,float) or not isfinite(v) or not lo<=v<=hi:
            raise ValueError(f"surtido.{k}: valor inválido")
    return p


def politica(p,cambios):
    ofrecer=p["ofrecer_alternativas"]
    for x in cambios:
        if set(x)-{"tipo","desde","hasta"}!={"ofrecer_alternativas"} or type(x["ofrecer_alternativas"]) is not bool:
            raise ValueError("surtido: solo se puede decidir ofrecer_alternativas")
        ofrecer=x["ofrecer_alternativas"]
    return ofrecer


def variante(cfg,e):
    if e not in ESCENARIOS:
        raise ValueError("escenario surtido desconocido")
    c=deepcopy(cfg)
    c.pop("surtido",None)
    if e!="historico":
        p=dict(BASE)
        if e in ("solo_sustitucion","ambos","memoria_larga","sustitucion_baja"):
            p.update(ofrecer_alternativas=True,prob_acepta=.9 if e!="sustitucion_baja" else .2)
        if e in ("solo_memoria","ambos","memoria_larga","sustitucion_baja"):
            p["peso_retorno"]=3.
        if e=="memoria_larga":
            p["olvido_mediana_dias"]=60.
        c["surtido"]=p
        parametros(c)
    return c


def ofrecer(a,hay,precios,p,activo):
    if not activo:
        return None
    return next((b for b in ALTERNATIVAS.get(a,()) if b in precios and
                 precios[b]<=precios[a]*p["precio_max_rel"] and hay(b)),None)


def acepta(p,compromiso,sorteo):
    return sorteo < p["prob_acepta"]*(1-compromiso)


def severidad(lineas,compromiso,p):
    """La primera línea representa el motivo principal aproximado, no medido."""
    pesos=[2 if j==0 else 1 for j in range(len(lineas))]
    cargas=[1 if x["elegido"] is None else p["residuo_sustitucion"] if x["elegido"]!=x["solicitado"] else 0.
             for x in lineas]
    return (0.5+0.5*compromiso)*sum(w*v for w,v in zip(pesos,cargas))/sum(pesos) if pesos else 0.


def actualizar(nivel,experiencia,p):
    return nivel+p["aprende"]*(experiencia-nivel)


def olvidar(nivel,p):
    return nivel*2**(-1/p["olvido_mediana_dias"])
