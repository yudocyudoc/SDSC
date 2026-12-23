"""Evaluador del custodio. No se importa en la API ni se entrega al investigador."""
from copy import deepcopy
from datetime import date, timedelta
from statistics import mean, stdev
from math import sqrt, isfinite
from concurrent.futures import ProcessPoolExecutor
from . import ensayo
from .mundo import simular

CASOS, REPETICIONES, DIAS, ELEGIBLES = 12, 48, 91, 78
CRITICO = 4.5


def calendario(c):
    corte = date.fromisoformat(c["fin"])
    return [(corte + timedelta(days=i)).isoformat() for i in range(1, DIAS+1)]


def intervalo(x, y, n=None):
    """Contraste pareado x-y en pesos acumulados o minutos."""
    n = REPETICIONES if n is None else n
    if len(x) != n or len(y) != n:
        raise ValueError("Bloque incompleto")
    d = [a-b for a,b in zip(x,y)]
    if not all(map(isfinite,d)):
        raise ValueError("Medición no finita")
    m = mean(d)
    radio = CRITICO * stdev(d) / sqrt(len(d))
    return m-radio, m+radio


def validar(c):
    ensayo.validar(c)
    n = c["negocio_declarado"]
    if (not ensayo.activo(c) or n["dias_en_juego"] != ELEGIBLES or
            not 0 < len(c["opciones_ensayo"]) <= 6 or
            not 7 <= n["inicio_pico"] < n["fin_pico"] <= 20 or
            not all(isfinite(n[k]) and n[k] >= 0 for k in
                    ("espera_extra_aceptable","costo_observar_dia","costo_turno")) or
            n["costo_turno"] == 0):
        raise ValueError("Contrato económico incompleto")
    if c.get("corte_ensayo", c["fin"]) != c["fin"]:
        raise ValueError("Usar configuración original, antes de investigar")


def corrida(datos):
    c, shocks, indice, diario = datos
    c = deepcopy(c)
    fechas = calendario(c)
    elegibles = [f for f in fechas if date.fromisoformat(f).weekday() != 6]
    n = c["negocio_declarado"]
    if len(shocks) != DIAS:
        raise ValueError("Calendario incompleto")
    c.setdefault("innovaciones", {}).update(zip(fechas, shocks))
    c["fin"] = fechas[-1]
    dias, observados = 0, set()
    for evento in diario:
        if "accion" in evento:
            tramo = fechas[dias:dias+evento["dias"]]
            if (evento["desde"],evento["hasta"]) != (tramo[0],tramo[-1]):
                raise ValueError("Diario desalineado")
            if evento["accion"] != "observar":
                ensayo.aplicar_peticion(c,evento["accion"],evento["plan"],tramo)
            dias += len(tramo)
        elif evento.get("tabla") in ("pico","cronometro"):
            observados.update(f for f in fechas if evento["inicio"] <= f <= evento["fin"]
                              and f in evento.get("fechas",[f]) and
                              (date.fromisoformat(f).weekday()!=6 or
                               (evento["desde"]<15 and evento["hasta"]>8)))
    if dias > ensayo.DIAS:
        raise ValueError("Exceso de días")
    observados.intersection_update(fechas[:dias])
    if indice:
        ensayo.aplicar(c,c["opciones_ensayo"][indice-1],[f for f in elegibles if f in fechas[dias:]])
    r = simular(c)
    g = r["gestion"][-DIAS:]
    if [x["fecha"] for x in g] != fechas:
        raise ValueError("Faltan días en el cierre")
    espera = [x["espera_min"] for x in r["visitas"] if x["dia"] in elegibles
              and x["canal"] != "delivery" and x["ticket"]
              and n["inicio_pico"]*3600 <= x["llega"] < n["fin_pico"]*3600]
    if not espera:
        raise ValueError("Sin observaciones para comparar espera")
    costo = len(observados)*n["costo_observar_dia"]
    return dict(margen=float(sum(x["margen"] for x in g))-costo,
                espera=float(mean(espera)), observacion=costo,
                margen28=float(sum(x["margen"] for x in g[:28]))-costo)


def simular_opciones(c, panel, trabajadores=2, recorrido=None):
    validar(c)
    if len(panel)!=REPETICIONES or len(set(map(tuple,panel)))!=REPETICIONES:
        raise ValueError("Se requieren repeticiones distintas")
    opciones = range(len(c["opciones_ensayo"])+1)
    if recorrido is not None:
        i, diario = recorrido
        if type(i) is not int or i not in opciones:
            raise ValueError
        opciones = [i]
    else:
        diario = []
    with ProcessPoolExecutor(max_workers=trabajadores) as pool:
        filas = list(pool.map(corrida, ((c,x,i,diario) for i in opciones for x in panel)))
    return [filas[j:j+REPETICIONES] for j in range(0,len(filas),REPETICIONES)]


def calificar(c, filas, eleccion, miran):
    return _calificar(c, filas, eleccion, miran, REPETICIONES)


def _calificar(c, filas, eleccion, miran, repeticiones):
    validar(c)
    if len(filas)!=1+len(c["opciones_ensayo"]):
        raise ValueError("Menú incompleto")
    n = c["negocio_declarado"]
    tol = .25*n["costo_turno"]*ELEGIBLES
    valor = [[r["margen"] for r in op] for op in filas]
    espera = [[r["espera"] for r in op] for op in filas]
    limites = [intervalo(w,espera[0],repeticiones) for w in espera]
    aptas = [i for i,(_,hi) in enumerate(limites) if hi<=n["espera_extra_aceptable"]]
    posibles = [i for i,(lo,_) in enumerate(limites) if lo<=n["espera_extra_aceptable"]]
    mejor = max(aptas,key=lambda i:mean(valor[i]))
    salida = dict(miran_desconocido=miran=="desconocido", tolerancia_mxn=tol,
                  mejor_media_viable=mejor, espera_intervalos=limites)
    if eleccion in ("falta_evidencia","sin_modelo"):
        return dict(salida,estado=eleccion,optima=None,aceptable=None,perdida_mxn=None)
    i = eleccion
    if type(i) is not int or i not in range(len(filas)):
        raise ValueError("Opción ajena al menú")
    vs = {j:intervalo(valor[j],valor[i],repeticiones) for j in posibles}
    bajo = max([0]+[vs[j][0] for j in aptas])
    alto = max([0]+[v[1] for v in vs.values()])
    exacta = i in aptas and all(hi < 0 for j,(_,hi) in vs.items() if j!=i)
    if i not in posibles:
        estado, aceptable = "excede_espera", False
    elif i not in aptas:
        estado, aceptable = "espera_incierta", None
    elif exacta:
        estado, aceptable = "optima", True
    elif alto <= tol:
        estado, aceptable = ("empate_practico" if bajo==0 else "aceptable"), True
    elif bajo > tol:
        estado, aceptable = "inferior", False
    else:
        estado, aceptable = "inconclusa", None
    return dict(salida, estado=estado, optima=exacta, aceptable=aceptable,
                coincide_mejor_media=i in aptas and mean(valor[i])==mean(valor[mejor]),
                perdida_mxn=max(0,mean(valor[mejor])-mean(valor[i])) if i in aptas else None,
                intervalo_perdida=[bajo,alto] if i in aptas else None)


def sesiones_comparables(c, futuro):
    """Generar tres configuraciones aisladas. Cada sesión necesita su propia base y clave."""
    validar(c)
    if len(futuro) != ensayo.DIAS or any(type(x) is not int or x<0 for x in futuro):
        raise ValueError("Calendario de investigación inválido")
    return {nombre:dict(deepcopy(c), futuro_comun=dict(zip(calendario(c), futuro)))
            for nombre in ("buffalo","regla","mantener")}
