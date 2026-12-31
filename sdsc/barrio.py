"""Perfil opcional. Las unidades de inventario son g, ml y piezas."""
from collections import defaultdict
from math import isfinite
import numpy as np

# Precio, segundos de trabajo, estaciones, receta. Sólo siete preferencias del motor.
CARTA = {
    "espresso": (45, 38, 1, {"cafe_g":18}),
    "americano": (50, 48, 1, {"cafe_g":18}),
    "capuchino": (60, 86, 1, {"cafe_g":18, "leche_ml":180}),
    "latte": (65, 88, 1, {"cafe_g":18, "leche_ml":260}),
    "latte_avena": (80, 90, 1, {"cafe_g":18, "avena_ml":260}),
    "cortado": (55, 62, 1, {"cafe_g":18, "leche_ml":60}),
    "latte_frio": (70, 75, 1, {"cafe_g":18, "leche_ml":200}),
    "pan_dulce": (30, 0, 0, {"pan_dulce_pza":1}),
    "cuernito_jamon": (65, 0, 0, {"cuernito_jamon_pza":1}),
    "chapata": (95, 0, 0, {"chapata_pza":1}),
    "gelatina_yogurt": (38, 0, 0, {"gelatina_yogurt_pza":1}),
}
FRESCOS = dict(pan_dulce_pza=28, cuernito_jamon_pza=14, chapata_pza=10, gelatina_yogurt_pza=9)
COLUMNAS = {
    "observacion": "fecha hora formados articulos_pendientes salidas",
    "banqueta": "fecha hora peatones",
    "muestra": "fecha hora integrantes pago_observado espera_min",
    "terminal": "fecha hora ticket_id importe",
    "entrevista": "pregunta respuesta calidad",
}
UNIDADES = {
    "observacion":"Foto manual cada 5 min en grupos y artículos en cola. Salidas de grupos sin formarse o por abandono durante los 5 min siguientes. Conteos imperfectos.",
    "pos":"Línea de artículo registrada. Contar tickets distintos, incluye app.",
    "sensor":"Entradas de personas estimadas por 5 min, sin pedidos remotos. Fila en grupos.",
    "salon":"Mesas y plazas reservadas cada 5 min, no presencia física.",
    "comandas":"Una bebida por fila. El cierre puede demorarse o faltar.",
    "contexto":"Día local, lluvia en mm y máxima en °C.",
    "banqueta":"Pasos de personas frente al local por 15 min, incluye quienes entran.",
    "muestra":"Grupo presencial seguido desde llegada hasta desenlace. Espera hasta entrega sólo si compró.",
    "muestra_surtido":"Muestra presencial en caja; líneas solicitadas, no disponibles, ofertas, sustituciones y omisiones. Pago observado. No mide confianza.",
    "terminal":"Cobro presencial con tarjeta en MXN. Folio conciliable con POS.",
    "entrevista":"Declaración del encargado. No equivale a una medición.",
}


def validar(p, insumos):
    if set(p["costos"]) != set(insumos) | set(FRESCOS):
        raise ValueError("Falta o sobra un costo unitario")
    for x in [*p["costos"].values(), *p["fijos_mes"].values(), p["segundos_comida"]]:
        if not isfinite(x) or x < 0:
            raise ValueError("Costo o duración inválida")
    for k in ("paso","tarjeta","muestreo","omision","error_grupo","compra_acompanante"):
        if not 0 <= p[k] <= 1:
            raise ValueError(k)
    if not 0 <= p["captacion"] <= 20:
        raise ValueError("Multiplicador de captación")
    if not 0 <= p["desde"] < p["hasta"] <= 24:
        raise ValueError("Horario de muestreo")


def calle(p, local, llega, disponible, deseo, rng):
    # La oportunidad de pasar y la decisión de entrar son sorteos separados.
    remoto = local.azar[:,0] < local.p["delivery"]
    pasa = disponible & (rng.random(len(llega)) < p["paso"])
    interes = pasa & (rng.random(len(llega)) < np.minimum(1., deseo*p["captacion"]))
    # Sólo una intención de entrar se puede sustituir por una orden remota.
    app = interes & remoto
    entra = interes & ~remoto
    pasa &= ~app
    idx = (llega[pasa]//900).astype(int)
    tot = np.bincount(idx, weights=local.grupos[pasa], minlength=96)
    return entra | app, tot


def pedido(grupo, primera, hambre, seleccion, comidas, bebidas, p, rng):
    articulos = [primera]
    if hambre:
        articulos.append(comidas[np.searchsorted([.45,.70,.88], seleccion)])
    for _ in range(grupo-1):
        if rng.random() < p["compra_acompanante"]:
            articulos.append(bebidas[rng.integers(len(bebidas))])
        if rng.random() < .22:
            articulos.append(comidas[rng.integers(len(comidas))])
    return articulos


def costear(g, p, inventario, lineas):
    costo = p["costos"]
    usado = sum(x[4]*costo[x[1]] for x in inventario)
    merma = sum(x[5]*costo[x[1]] for x in inventario)
    tarjeta = sum(x[4] for x in lineas if x[5]=="tarjeta")*p["tarjeta"]
    g.update(insumos=round(usado,2), merma=round(merma,2), terminal=round(tarjeta,2),
             variable=round(usado+merma+tarjeta,2), fijo=round(sum(p["fijos_mes"].values())/30,2))
    g["margen"] = round(g["ventas"]-sum(g[k] for k in ("variable","fijo","nomina","gastos_app")),2)


def observar(p, R, T, azar, hora):
    T.update({k:[] for k in COLUMNAS})
    def programado(tabla, fecha, segundo):
        # Los diagnósticos fuera de la sesión conservan el diseño completo.
        if "agenda" not in p:
            return tabla=="banqueta" or p["desde"] <= segundo/3600 < p["hasta"]
        return any(a["tabla"] == tabla and a["inicio"] <= fecha <= a["fin"]
                   and ("fechas" not in a or fecha in a["fechas"])
                   and a["desde"]*3600 <= segundo < a["hasta"]*3600 for a in p["agenda"])

    if any(a["tabla"] == "observacion" for a in p.get("agenda", [])):
        salidas = defaultdict(int)
        for v in R["visitas"]:
            if v["canal"] == "delivery" or v["resultado"] not in ("no_se_formo", "abandono"):
                continue
            t = v["llega"] + (60*v["espera_min"] if v["resultado"] == "abandono" else 0)
            salidas[v["dia"], 300*int(t//300)] += 1
        for f, t, fila, pendientes in R["fila"]:
            if programado("observacion", f, t):
                r = azar(f, 85 + int(t//300))
                def contar(n):
                    return int(r.binomial(n, 1-p["omision"]) + r.poisson(.02))
                T["observacion"].append(dict(fecha=f, hora=hora(t), formados=contar(fila),
                    articulos_pendientes=contar(pendientes), salidas=contar(salidas[f,t])))

    for x in R["calle"]:
        if not programado("banqueta", x["fecha"], x["segundo"]):
            continue
        n = azar(x["fecha"],15).binomial(x["personas"],1-p["omision"])
        T["banqueta"].append(dict(fecha=x["fecha"],hora=hora(x["segundo"]),peatones=int(n)))
    for v in R["visitas"]:
        if v["canal"]=="delivery" or not programado("muestra", v["dia"], v["llega"]):
            continue
        r = azar(v["dia"],16)
        if r.random() >= p["muestreo"]:
            continue
        n = v["grupo"] + (int(r.choice([-1,1])) if r.random()<p["error_grupo"] else 0)
        pago = bool(v["ticket"])
        T["muestra"].append(dict(fecha=v["dia"], hora=hora(v["llega"]),integrantes=max(1,n),
            pago_observado=pago, espera_min=round(max(0,v["espera_min"]+r.normal(0,.25)),1) if pago else None))
    if "experiencia_surtido_real" in R:
        T["muestra_surtido"]=[]
        for x in R["experiencia_surtido_real"]:
            if x["canal"]=="delivery" or not programado("muestra_surtido",x["fecha"],x["segundo"]):
                continue
            r=azar(x["fecha"],91)
            if r.random() >= p["muestreo"] or r.random()<p["omision"]:
                continue
            T["muestra_surtido"].append(dict(fecha=x["fecha"],hora=hora(x["segundo"]),
                **{k:x[k] for k in ("primer_articulo","agotados","pedidas","faltantes","ofertas","sustituidas","omitidas","pago_observado")}))
    pagos = defaultdict(int)
    for f, tk, t, _, importe, medio, *_ in R["lineas"]:
        if medio=="tarjeta":
            pagos[f,tk,t]+=importe
    T["terminal"] = [dict(fecha=f,hora=hora(t),ticket_id=tk,importe=a) for (f,tk,t),a in pagos.items()]
    T["entrevista"] = [dict(pregunta=k,respuesta=v["respuesta"],calidad=v["calidad"])
                       for k,v in p["encargado"].items()]
