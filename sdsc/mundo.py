"""Simulador del barrio y la barra. Devuelve lo que pasó; `registros.py` decide qué quedó registrado.

Cada fuente de azar depende de (semilla, día, uso) y se asigna por persona. Así, un cambio en la
cafetería no altera el azar de los demás días ni de las demás personas.
"""
import heapq
from collections import deque
from datetime import date, timedelta
from zlib import crc32

import numpy as np

from .local import Local
from .aprendizaje import Equipo, tarea
from . import mexico, urbano, variacion, clientela, llegadas, servicio, deterioro, abasto
from . import surtido as eleccion
from .mecanismos import controles, recordar, semilla_dia

CALENTAMIENTO = 140  # días previos que se simulan y se descartan
TIPOS = ["oficina", "residente", "estudiante", "freelance"]

# artículo: precio, segundos de manos, estaciones de espresso, receta
MENU = {
    "espresso": (38, 38, 1, {"cafe_g": 18, "vasos": 1}),
    "americano": (45, 48, 1, {"cafe_g": 18, "vasos": 1}),
    "capuchino": (62, 86, 1, {"cafe_g": 18, "leche_ml": 180, "vasos": 1}),
    "latte": (65, 88, 1, {"cafe_g": 18, "leche_ml": 260, "vasos": 1}),
    "latte_avena": (78, 90, 1, {"cafe_g": 18, "avena_ml": 260, "vasos": 1}),
    "chocolate": (60, 80, 0, {"chocolate_g": 30, "leche_ml": 250, "vasos": 1}),
    "te": (42, 35, 0, {"te_pza": 1, "vasos": 1}),
    "concha": (28, 0, 0, {"concha_pza": 1}),
    "croissant": (42, 0, 0, {"croissant_pza": 1}),
    "sandwich": (95, 0, 0, {"sandwich_pza": 1}),
}
BEBIDAS = [a for a, v in MENU.items() if v[1] > 0]
COMIDAS = [a for a, v in MENU.items() if v[1] == 0]
# insumo: (punto de pedido, nivel objetivo, días de entrega). El pan llega cada mañana.
INSUMOS = {
    "cafe_g": (11000, 26000, 2), "leche_ml": (52000, 110000, 1), "avena_ml": (9000, 22000, 2),
    "chocolate_g": (1200, 4000, 3), "te_pza": (50, 200, 3), "vasos": (700, 2500, 2),
}
PAN = {"concha_pza": 45, "croissant_pza": 35, "sandwich_pza": 22}
FESTIVOS = {"2027-01-01", "2027-02-01", "2027-03-15", "2027-03-25", "2027-03-26", "2027-05-01", "2027-09-16"}
ESTACION_S = servicio.BASE["estacion_s"]  # referencia histórica; ley configurable


class CambioInvalido(ValueError):
    """Un cambio de personal que no podría ocurrir."""


def azar(semilla, dia, uso):
    if isinstance(semilla, variacion.Semillas):
        semilla = semilla.para(dia, uso)
    return np.random.default_rng([semilla, dia + 1000, uso])


def horario(fecha):
    return (8 * 3600, 15 * 3600) if fecha.weekday() == 6 else (7 * 3600, 20 * 3600)


def poblacion(cfg):
    n, r = cfg["personas"], azar(cfg["semilla"], -999, 0)
    u = cfg.get("urbano")
    pc = clientela.parametros(cfg)
    pl = llegadas.parametros(cfg)
    tipo = r.choice(4, n, p=u["mezcla"] if u else [0.40, 0.33, 0.15, 0.12])
    hora = np.array(u["hora"] if u else [8.6, 11.0, 13.5, 11.5])[tipo] + r.normal(0, np.array(u["dispersion"] if u else [0.7, 2.9, 2.8, 2.2])[tipo])
    tarde = (r.random(n) < np.array(u["tarde"])[tipo]) if u else (tipo != 0) & (r.random(n) < 0.42)  # café y pan de la tarde
    hora = np.where(tarde, r.normal(pl["hora_tarde_media_h"], pl["hora_tarde_sigma_h"], n), hora)
    gusto = np.array([r.dirichlet([0.35, 1.3, 1.1, 1.5, 0.5, 0.4, 0.4]) for _ in range(n)])
    P = {
        "tipo": tipo, "hora": hora, "gusto": gusto.cumsum(1),
        "ganas": r.normal(pl["ganas_media_logit"], pl["ganas_sigma_logit"], n),
        "paciencia": r.lognormal(np.log(pc["paciencia_mediana_min"]), pc["paciencia_sigma_log"], n) * np.where(tipo == 0, pc["paciencia_oficina"], pc["paciencia_otros"]),
        "sens_precio": r.lognormal(0, 0.4, n) * np.where(tipo == 2, 1.6, 1.0),
        "come": r.beta(2, 5, n), "socio": r.random(n) < 0.18,
        "cerca_rival": r.random(n), "vinculos": r.integers(0, n, (n, 6)),
        "hibrido": r.random(n),
        "habito": r.beta(1, 4, n), "memoria": np.full(n, pc["memoria_inicial_min"], dtype=float), "calidad": np.ones(n),
    }
    if u:
        P["paciencia"] *= np.array(u["paciencia"])[tipo]
        P["sens_precio"] *= np.array(u["precio"])[tipo]
    return P


def clima(semilla, d, fecha):
    r = azar(semilla, d, 1)
    p = [.05, .06, .10, .22, .42, .68, .72, .72, .65, .35, .12, .05][fecha.month - 1]
    lluvia = round(float(r.gamma(1.6, 5)), 1) if r.random() < p else 0.0
    base = [22, 24, 26, 27, 27, 25, 24, 24, 23, 23, 22, 21][fecha.month - 1]
    return lluvia, round(float(base + r.normal(0, 1.8)), 1)


def vigentes(cfg, fecha, tipo):
    f = fecha.isoformat()
    return [c for c in cfg["cambios"] if c["tipo"] == tipo and c["desde"] <= f <= c.get("hasta", "9999")]


def revisar_plan(plan):
    for t in plan:
        if t["puesto"] not in ("caja", "barra") or not 0 <= t["inicio"] < t["fin"] <= 24 or t.get("ritmo", 1) <= 0:
            raise CambioInvalido(f"turno imposible de {t['persona']}")
        if any(o is not t and o["persona"] == t["persona"] and o["inicio"] < t["fin"] and o["fin"] > t["inicio"] for o in plan):
            raise CambioInvalido(f"{t['persona']} tendría dos turnos a la vez")


def indispensable(t, plan):
    """Sin esta persona, el puesto abriría vacío o quedaría solo más de una hora.

    Menos de una hora no cuenta: quien sale espera a su relevo.
    """
    libre, hasta = 0, t["inicio"]
    otros = sorted((o["inicio"], o["fin"]) for o in plan if o is not t and o["puesto"] == t["puesto"])
    if not any(a <= t["inicio"] < b for a, b in otros):
        return True
    for a, b in otros + [(t["fin"], t["fin"])]:
        libre = max(libre, min(a, t["fin"]) - hasta)
        hasta = max(hasta, b)
    return libre > 1


def turnos_del_dia(cfg, fecha, d):
    """Turnos reales. Cada quien falta o llega tarde por su cuenta; lo indispensable se cubre.

    Agregar a alguien no cambia las reglas de quienes ya estaban. Quitar a alguien sí puede volver
    indispensables a sus compañeros de puesto.
    """
    dom = fecha.weekday() == 6
    vive = cfg.get("variacion", {}).get("equipo")

    def planificar(dom):
        plan = [dict(t) for t in cfg["turnos"] if dom == t.get("domingo", False)]
        for t in plan:
            t["clave"] = indispensable(t, plan)
        for c in vigentes(cfg, fecha, "plantilla"):
            puestos = {t["puesto"] for t in plan if t["persona"] in c.get("quitar", [])}
            plan = [t for t in plan if t["persona"] not in c.get("quitar", [])]
            plan += [dict(t) for t in c.get("agregar", []) if dom == t.get("domingo", False)]
            for t in plan:
                if "clave" not in t or t["puesto"] in puestos:
                    t["clave"] = indispensable(t, plan)
            for t in plan:
                if c.get("respaldo") == t["persona"]:
                    t["clave"] = True
                relevo = c.get("relevo", {})
                if relevo.get("persona") == t["persona"]:
                    t["relevo"] = relevo
        return plan

    plan = planificar(dom)
    if vive and vive["descanso_semanal"] and not dom:
        # Primero cambia la plantilla titular; sólo después se cubren sus descansos.
        # Así, quitar un turno también quita el relevo que habría cubierto ese turno.
        plan = variacion.descansar(plan, planificar(True), fecha)
    revisar_plan(plan)
    salen, faltan = [], []
    for t in plan:
        base = semilla_dia(cfg, fecha)
        r = np.random.default_rng([base.para(d, 3) if isinstance(base, variacion.Semillas) else base, d + 1000, 3, crc32(t["persona"].encode())])
        falta, tarde = r.random() < 0.025, max(0, r.normal(1, 4)) * 60
        falta = falta or bool(vive and variacion.enfermo(vive, base, d, t["persona"], azar))
        if falta and not t["clave"]:
            faltan.append(t)
            continue
        salen.append({"persona": "suplente" if falta else t["persona"], "puesto": t["puesto"],
                      "ini": t["inicio"] * 3600 + (0 if t["clave"] else tarde), "fin": t["fin"] * 3600,
                      "ritmo": 1.15 if falta else t.get("ritmo", 1.0)})
        if "salario_hora" in t:
            if type(t["salario_hora"]) not in (int, float) or not np.isfinite(t["salario_hora"]) or not 0 <= t["salario_hora"] <= 10000:
                raise CambioInvalido("Salario por hora inválido")
            salen[-1]["salario_hora"] = t["salario_hora"]
        if "relevo" in t:
            salen[-1]["relevo"] = t["relevo"]
    for t in faltan:  # si faltaron todos los de un puesto, alguien suple al primero
        if not any(x["puesto"] == t["puesto"] and x["ini"] < t["fin"] * 3600 and x["fin"] > t["inicio"] * 3600 for x in salen):
            salen.append({"persona": "suplente", "puesto": t["puesto"], "ini": t["inicio"] * 3600, "fin": t["fin"] * 3600, "ritmo": 1.15})
            if "salario_hora" in t:
                salen[-1]["salario_hora"] = t["salario_hora"]
    return salen


def simular(cfg, *, entorno=None):
    pc = clientela.parametros(cfg)
    pl = llegadas.parametros(cfg)
    ps = servicio.parametros(cfg)
    pd = deterioro.parametros(cfg)
    pa = abasto.parametros(cfg)
    pu = eleccion.parametros(cfg)
    if pu is None and any(c["tipo"]=="surtido" for c in cfg["cambios"]):
        raise ValueError("cambio surtido requiere configuración surtido")
    if pa is None and any(c["tipo"] == "abasto" for c in cfg["cambios"]):
        raise ValueError("cambio de abasto requiere configuración de abasto")
    condicion = deterioro.Condicion(pd, cfg["estaciones"]) if pd is not None else None
    activos = controles(cfg)
    inicial = controles({})
    ini, fin = date.fromisoformat(cfg["inicio"]), date.fromisoformat(cfg["fin"])
    urban = cfg.get("urbano")
    clima_urbano = urbano.validar(cfg, CALENTAMIENTO) if urban else None
    base = variacion.Semillas(cfg["semilla"], cfg["semillas"]) if "semillas" in cfg else cfg["semilla"]
    s, n, P = base, cfg["personas"], poblacion(dict(cfg, semilla=base))
    varia = cfg.get("variacion", {})
    variacion.validar(varia)
    animo, vive = variacion.Dias(varia), varia.get("equipo")
    P["id"] = np.arange(n)
    if pu is not None:
        compromiso=azar(s,-999,89).random(n)
        desconfianza=np.zeros(n)
    hab, mem, cal = P["habito"], P["memoria"], P["calidad"]

    from . import barrio, pagos, operacion
    perfil = cfg.get("barrio")
    menu, pan, insumos = MENU, PAN, INSUMOS
    bebidas, comidas = BEBIDAS, COMIDAS
    if perfil is not None:
        if not perfil or "local" not in cfg:
            raise ValueError("Barrio requiere local y parámetros")
        menu, pan = barrio.CARTA, barrio.FRESCOS
        bebidas, comidas = list(menu)[:7], list(menu)[7:]
        insumos = {k:v for k,v in INSUMOS.items() if k not in ("te_pza","chocolate_g")}
        barrio.validar(perfil, insumos)
    op_base = cfg.get("operacion")
    deuda = operacion.Deuda() if op_base is not None else None
    if deuda:
        if not perfil:
            raise ValueError("operacion requiere barrio")
        operacion.validar(op_base)
        menu = dict(menu, cafe_del_dia=(op_base["lote"]["precio"], 0, 0, {}))
    stock = {k: float(v[1]) for k, v in insumos.items()} | {k: 0.0 for k in pan}
    lotes = {k: abasto.Lotes(pa[v],stock[k],-CALENTAMIENTO)
             for k,v in (("leche_ml","vida_leche_dias"),("avena_ml","vida_avena_dias"))
             if pa and pa[v] and k in stock}
    en_camino, compras28 = [], deque(maxlen=28)
    vendido_pan = {k: deque([v * 0.8] * 4, maxlen=4) for k, v in pan.items()}
    R = {k: [] for k in ("visitas", "lineas", "bebidas", "inventario", "turnos", "dias", "fila")}
    if varia:
        R["incidentes"] = []
    if cfg.get("traza_servicio"):
        R["servicio_real"] = []
    if condicion:
        R["condicion_real"] = []
    if pa:
        R["abasto_real"], R["pedidos_insumos"], R["faltantes_real"] = [], [], []
    if pu is not None:
        R["surtido_real"],R["experiencia_surtido_real"],R["surtido_diario"] = [],[],[]
    if cfg.get("perfil") not in (None, "cdmx-v1"):
        raise ValueError("perfil desconocido")
    mx = cfg.get("perfil") == "cdmx-v1"
    carta = {a: v[0] for a, v in menu.items()}
    if mx:
        carta.update(mexico.CARTA)
    ampliado = "local" in cfg
    if ampliado:
        R.update(salon=[], gestion=[], envios=[])
    if perfil:
        R["calle"] = []
    if deuda:
        R["operacion"] = []
    financiero = cfg.get("pagos")
    if "pagos" in cfg:
        if not perfil or not financiero:
            raise ValueError("Pagos requiere perfil barrio")
        pagos.validar(financiero)
        afinidad = azar(s, -999, 65).random(n)
        R["movimientos"] = []
    equipo = Equipo(cfg) if "aprendizaje" in cfg else None
    if equipo:
        R["practica"] = equipo.historial
        R["tutorias"] = equipo.sesiones
    practica = {"caja": 0, "barra": 0}
    refuerzo = False
    num = 0
    ajuste = variacion.AjusteLote(varia["lote"]) if deuda and "lote" in varia else None
    generacion = 0
    for d in range(-CALENTAMIENTO, (fin - ini).days + 1):
        f = ini + timedelta(days=d)
        fs, real, dow = f.isoformat(), d >= 0, f.weekday()
        s = semilla_dia(cfg, f)
        if "clientes" in varia and f.day == 1:
            generacion += 1
            se_van = np.flatnonzero(azar(s, d, 83).random(n) < varia["clientes"]["rotacion_mes"])
            nuevos = poblacion(dict(cfg, semilla=int(azar(s, d, 83).integers(2**31))))
            variacion.mudar(P, nuevos, se_van, generacion, n, compras28)
            if pu is not None:
                compromiso[se_van]=azar(s,d,89).random(n)[se_van]
                desconfianza[se_van]=0.
            if financiero:
                afinidad[se_van] = azar(s, d, 87).random(n)[se_van]
        if financiero:
            condiciones = financiero.copy()
            for regla in vigentes(cfg, f, "pagos"):
                cambios = {k:v for k,v in regla.items() if k not in ("desde","hasta","tipo")}
                if cambios.keys() - (set(pagos.TASAS) | {"sin_red"}):
                    raise ValueError("Cambio de pagos desconocido")
                condiciones.update(cambios)
            pagos.validar(condiciones)
            rng_pago, rng_cierre = azar(s,d,66), azar(s,d,67)
            movimientos = []
        mecanismos = activos if real else inicial
        abre, cierra = horario(f)
        lluvia, temp = clima_urbano[f] if urban else (mexico.clima(azar(s, d, 1), f) if mx else clima(s, d, f))
        festivo = urbano.calendario(f) if urban else fs in FESTIVOS
        op = None
        if deuda:
            op = {k:dict(v) for k,v in op_base.items()}
            for cambio in vigentes(cfg,f,"operacion"):
                for k in op:
                    if k in cambio: op[k].update(cambio[k])
            if ajuste: ajuste.aplicar(op["lote"], d, dow == 0)
            operacion.validar(op)
            cafe = operacion.Lote(op["lote"])
            deuda.abrir(op["tareas"])
            opcion = azar(s,d,73).random(n)
            visibilidad = azar(s,d,74).random(n)
            orientados=orientacion_s=servicio_lote_s=0
        # --- mañana: llegan compras y pan ---
        apertura = dict(stock)
        politica_abasto = abasto.politica(pa, vigentes(cfg,f,"abasto")) if pa else None
        caducada = dict.fromkeys(stock,0.)
        for k,lote in lotes.items():
            caducada[k] = lote.caducar(d)
            stock[k] -= caducada[k]
        entra = dict.fromkeys(stock, 0.0)
        for x in [x for x in en_camino if x[0] <= d]:
            entra[x[1]] += x[2]
            en_camino.remove(x)
        for k, base in pan.items():
            entra[k] += round(1.12 * np.mean(vendido_pan[k])) + 3 if not festivo else base // 3
            if pa:
                entra[k] = round(entra[k]*politica_abasto["pan_factor"])
        for k, v in entra.items():
            stock[k] += v
            if k in lotes:
                lotes[k].recibir(d,v)
        # --- quién decide venir ---
        precio = carta.copy()
        if op: precio["cafe_del_dia"] = op["lote"]["precio"]
        for c in vigentes(cfg, f, "precio"):
            for a in c.get("articulos", list(menu)):
                precio[a] = int(round(precio[a] * c["factor"]))
        rel = np.mean([precio[a] / carta[a] for a in bebidas])
        t = P["tipo"]
        reaccion = urban["sensibilidad_espera"] if urban else 1.
        u = P["ganas"] + pc["peso_habito"] * hab - pc["peso_espera"] * reaccion * mem / P["paciencia"] + pc["peso_calidad"] * (cal - 1)
        if pu is not None:
            desconfianza=eleccion.olvidar(desconfianza,pu)
            if pu["peso_retorno"]:
                u -= pu["peso_retorno"]*desconfianza
            ofrece=eleccion.politica(pu,vigentes(cfg,f,"surtido"))
            sorteo_surtido=azar(s,d,88).random(n)
        u = u - 1.7 * P["sens_precio"] * (rel - 1) - (np.array(urban["lluvia"])[t] if urban else .035) * min(lluvia, 20)
        if urban and dow >= 5:
            u += np.array(urban["semana_sabado" if dow == 5 else "semana_domingo"])[t]
        else:
            u = u + np.array([[.35, -.15, .15, .1], [-2.4, .35, -.5, 0], [-3.2, .3, -1.2, -.3]])[0 if dow < 5 else dow - 4][t]
        if festivo:
            u = u + np.array(urban["preferencia_festivo"] if urban else [-2.8, -.2, -1.2, -.4])[t]
        if urban and any(a <= fs <= b for a, b in urban.get("vacaciones_estudiante", [])):
            u = u - 1.8 * (t == 2)
        for c in vigentes(cfg, f, "competencia"):
            u = u - c["fuerza"] * P["cerca_rival"]
        r = azar(s, d, 2)
        uno, hora, gusto, come, pide2, ruido, paga, svc = (r.random(n), r.normal(0, pl["hora_visita_sigma_h"], n), r.random(n),
            r.random((n, 2)), r.random(n), r.lognormal(0, pc["variacion_visita_sigma_log"], n), r.random(n), r.lognormal(0, .28, (n, 4)))
        if "local" in cfg:
            u += np.log(cfg["local"]["demanda"])
        llega = (P["hora"] + hora) * 3600
        if varia:
            extra, lleva = animo.efecto(azar, s, d, f, llega, abre, cierra)
            llega = llegadas.limitar_rafagas(llega, lleva, abre, cierra) if pl["rafagas_conservar_horario"] else lleva
            u = u + extra
        deseo = 1 / (1 + np.exp(-u))
        viene = np.ones(n, dtype=bool) if perfil else uno < deseo
        for c in vigentes(cfg, f, "oficinas"):
            viene &= ~((t == 0) & (P["hibrido"] < c["fraccion"]))
        viene &= (llega >= abre) & (llega < cierra - 300)
        local = None
        if ampliado:
            params = dict(cfg["local"])
            for cambio in vigentes(cfg, f, "local"):
                params.update({k:v for k,v in cambio.items() if k not in ("tipo","desde","hasta")})
            local = Local(params, azar(s,d,30), n, t, cierra, grupos=llegadas.grupos(pl, dow))
            if perfil:
                dia = perfil.copy()
                for cambio in vigentes(cfg, f, "calle"):
                    dia.update({k:cambio[k] for k in ("paso","captacion") if k in cambio})
                    barrio.validar(dia, insumos)
                viene, pasos = barrio.calle(dia, local, llega, viene, deseo, azar(s,d,41))
                carta_rng = azar(s,d,42)
                if real:
                    R["calle"].extend(dict(fecha=fs, segundo=m, personas=int(pasos[m//900]))
                                      for m in range(abre,cierra,900))
            elif mx:
                local.estancia = mexico.permanencias(azar(s, d, 31), n)
            inicio_lineas = len(R["lineas"])
        quien = np.flatnonzero(viene)
        calidad_hoy = min([c["nivel"] for c in vigentes(cfg, f, "calidad")], default=1.0)
        # --- operación por eventos ---
        turnos = turnos_del_dia(cfg, f, d)
        for x in turnos:
            if not equipo and x["persona"] == "__extra__":
                puesto = x["puesto"]
                x["ritmo"] *= 1 + cfg.get("demora_novato", .30) * .8 ** practica[puesto]
                practica[puesto] += 1
            if vive:
                x["ritmo"] *= variacion.ritmo_del_dia(vive, s, d, x["persona"], azar)
        if entorno is not None and real:
            entorno.abrir(fs, turnos)
        refuerzo = refuerzo and mecanismos["refuerzo"]
        if local and refuerzo:
            turnos.append(dict(persona="apoyo", puesto="caja", ini=abre, fin=abre+3*3600, ritmo=1.0))
        aprender = equipo if real else None
        if aprender:
            aprender.abrir(fs, turnos)
        V, Q, fila, cola = {}, [], deque(), deque()
        experiencias_surtido = {} if pu is not None else None
        libres = {"caja": [], "barra": []}
        est_libres = min([c["numero"] for c in vigentes(cfg, f, "estaciones")][-1:], default=cfg["estaciones"])
        extracciones, extra_maquina_s, expuestos = 0, 0., set()
        sec, consumo, ventas_pan = 0, dict.fromkeys(stock, 0.0), dict.fromkeys(pan, 0)

        def ev(tt, que, dato):
            nonlocal sec
            sec += 1
            heapq.heappush(Q, (tt, sec, que, dato))

        for i in quien:
            ev(float(llega[i]), "llega", int(i))
        for x in turnos:
            x["activo"] = False
            ev(x["ini"], "entra", x)
            ev(x["fin"], "sale", x)
            if "relevo" in x:
                r = x["relevo"]
                ev(max(x["ini"], r["inicio"]*3600), "cambia", (x, r["puesto"]))
                if r["fin"]*3600 < x["fin"]:
                    ev(r["fin"]*3600, "cambia", (x, x["puesto"]))
        if aprender:
            for inicio, sesion in aprender.agenda:
                ev(inicio, "formacion", sesion)
        for m in range(abre, cierra, 300):
            ev(m, "foto", m)
        if vive:
            for m, x in variacion.pausas(vive, turnos):
                x["pausa"] = 60 * vive["pausa_min"]
                ev(m, "pausa", x)
        if "fallas" in varia:
            for m, dura in variacion.fallas(varia["fallas"], azar, s, d, abre, cierra):
                ev(m, "falla", None)
                ev(m + dura, "estacion", 1)
                if real: R["incidentes"].append(dict(fecha=fs, segundo=round(m), minutos=round(dura/60, 1), que="estacion"))
        repite = azar(s, d, 86).random(n) if "rehacer" in varia else None

        def receta(a, i):
            base = menu[a][3]
            if perfil and (a in bebidas or a == "cafe_del_dia") and V[i]["canal"] != "salon":
                return dict(base, vasos=1)
            return base

        def hay(a, i):
            return all(stock[k] >= q for k, q in receta(a, i).items())

        def cobrar(tt, i):
            """Elige artículos según lo disponible. Devuelve las líneas o [] si no halló lo que quería."""
            b = bebidas[min(int(np.searchsorted(P["gusto"][i], gusto[i])), 6)]
            if perfil:
                out = barrio.pedido(V[i]["grupo"], b, come[i,0] < P["come"][i]*.9,
                                   come[i,1], comidas, bebidas, perfil, carta_rng)
            else:
                if not hay(b, i):
                    b = next((x for x in ("americano", "te") if hay(x, i)), None) if pide2[i] < .5 else None
                out = [b] if b else []
                if b and pide2[i] > .86 and hay(b, i):
                    out.append(b)
                if come[i, 0] < P["come"][i] * .9:
                    c = comidas[0 if come[i, 1] < .45 else 1 if come[i, 1] < .8 else 2]
                    if hay(c, i):
                        out.append(c)
                if local and b:
                    out.extend([b] * (V[i]["grupo"]-1))
            hechos = []
            if op and V[i]["canal"]!="delivery" and (V[i].get("prefiere_lote") or (op["lote"]["anuncio"]=="caja" and opcion[i]<op["lote"]["sustitucion"])) and cafe.disponible(tt):
                for j,a in enumerate(out):
                    if a in ("americano","espresso"):
                        if hay("cafe_del_dia", i): out[j]="cafe_del_dia"
                        break
            lineas_surtido=[]
            for a in out:
                original,oferta = a,None
                if not hay(a, i):
                    if pa and real:
                        R["faltantes_real"].append(dict(fecha=fs,segundo=tt,persona=int(i),articulo=a,
                            insumos=";".join(k for k,q in receta(a,i).items() if stock[k]<q)))
                    if pu is not None:
                        oferta=eleccion.ofrecer(a,lambda b:hay(b,i),precio,pu,ofrece)
                        if oferta is not None and eleccion.acepta(pu,compromiso[i],sorteo_surtido[i]):
                            a=oferta
                        else:
                            lineas_surtido.append(dict(solicitado=original,ofrecido=oferta,elegido=None))
                            continue
                    else:
                        continue
                if pu is not None:
                    lineas_surtido.append(dict(solicitado=original,ofrecido=oferta,elegido=a))
                for k, q in receta(a, i).items():
                    usa = min(stock[k], q * (svc[i, 3] ** .3 * 1.05 if k.endswith(("_g", "_ml")) else 1))
                    stock[k] -= usa
                    consumo[k] += usa
                    if k in pan:
                        ventas_pan[k] += 1
                hechos.append(a)
            if pu is not None:
                experiencias_surtido[i]=(tt,lineas_surtido)
            return hechos

        def trazar_servicio(x, nombre, tt, dur, unidades=1):
            if real and "servicio_real" in R:
                R["servicio_real"].append(dict(fecha=fs, persona=x["persona"],
                    puesto=x["puesto"], tarea=nombre, inicio_s=tt,
                    fin_s=tt+dur, unidades=unidades))

        def trabajo_auxiliar(tt, protegido):
            if not op or tt >= cierra: return
            t = op["tareas"]
            if protegido != (t["politica"] == "protegida" and tt >= t["proteger_desde"]*3600):
                return
            for puesto in ("caja","barra"):
                for x in list(libres[puesto]):
                    dur = min(t["bloque_s"], x["fin"]-tt, cierra-tt)
                    pedido = deuda.tomar(puesto,dur,tt,t["ventanas"]) if dur>0 else None
                    if pedido:
                        nombre, dur = pedido
                        trazar_servicio(x, nombre, tt, dur)
                        libres[puesto].remove(x)
                        x["ocupado"]=tt+dur
                        ev(tt+dur,"fin_auxiliar",x)

        def interrumpir(tt):
            # A solas, la pausa termina en cuanto alguien espera. Lo que faltó de descanso queda pendiente.
            for puesto, espera in (("caja", fila), ("barra", cola)):
                if espera and not any(x["activo"] and x["puesto"] == puesto for x in turnos):
                    for x in turnos:
                        if x["puesto"] == puesto and x.get("regresa", 0) > tt and "salio" not in x:
                            falta = x["regresa"] - tt
                            x["pausa"] += falta
                            x["descansado"] -= falta
                            x["regresa"] = tt
                            ev(tt, "fin_pausa", x)
                            break

        def avanzar(tt):
            nonlocal est_libres, num, extracciones, extra_maquina_s
            if vive: interrumpir(tt)
            trabajo_auxiliar(tt, True)
            while fila and libres["caja"]:
                i = fila.popleft()
                if V[i]["resultado"]:
                    continue
                x = libres["caja"].pop(0)
                V[i]["atiende"] = tt
                # Mantener el orden aritmético histórico para la ley por defecto.
                escala_caja = (params["demora_caja"] if local else 1)
                if ps["caja_ley"] == "lognormal":
                    dur = ps["caja_mediana_s"] * escala_caja * x["ritmo"] * svc[i, 0]
                else:
                    dur = servicio.caja_base(ps, svc[i, 0]) * escala_caja * x["ritmo"]
                dur *= servicio.factor(ps, x["persona"], "cobro")
                if op and V[i].get("orientado"):
                    dur=max(10,dur-op["orientacion"]["ahorro_s"])
                if vive:
                    dur = variacion.esfuerzo(vive, x, tt, len(fila), dur)
                if aprender:
                    dur *= aprender.factor(x, "cobro")
                    x["ocupado"] = tt + dur
                trazar_servicio(x, "cobro", tt, dur)
                ev(tt + dur, "cobrado", (i, x))
            while cola and libres["barra"]:
                lote = [cola[0]]  # dos bebidas iguales seguidas se preparan juntas
                if ps["agrupar_iguales"] and len(cola) > 1 and cola[1]["articulo"] == cola[0]["articulo"]:
                    lote.append(cola[1])
                pide = sum(menu[b["articulo"]][2] for b in lote)
                if pide > est_libres:
                    if est_libres < 1 or len(lote) == 1:
                        break
                    lote, pide = lote[:1], menu[lote[0]["articulo"]][2]
                for _ in lote:
                    cola.popleft()
                x = libres["barra"].pop(0)
                est_libres -= pide
                dur = sum((menu[b["articulo"]][1] or perfil["segundos_comida"]) * servicio.ruido_barra(ps, svc[b["persona"], 1 + j % 2]) * (1 if j == 0 else ps["segundo_factor"]) * servicio.factor(ps, x["persona"], tarea(b["articulo"], bebidas)) for j, b in enumerate(lote)) * x["ritmo"]
                if vive:
                    dur = variacion.esfuerzo(vive, x, tt, len(cola), dur)
                if aprender:
                    dur *= aprender.factor(x, tarea(lote[0]["articulo"], bebidas))
                    x["ocupado"] = tt + dur
                ocupacion_estacion = min(ps["estacion_s"], dur)
                if condicion and pide:
                    extra = condicion.extra_s(ocupacion_estacion)
                    extracciones += pide
                    extra_maquina_s += extra * pide
                    ocupacion_estacion += extra
                    dur += extra
                    if vive and extra:
                        x["carga"] = 1 - (1 - x["carga"]) * np.exp(-extra / 3600)
                        x["termina"] += extra
                    # Si se documenta ocupación para formación, incluir también la espera de máquina.
                    if aprender:
                        x["ocupado"] = tt + dur
                for b in lote:
                    b.update(inicio=tt, barista=x["persona"])
                    if real and cfg.get("traza_visor"):
                        V[b["persona"]].setdefault("inicio_barra", tt)
                if pide:
                    ev(tt + ocupacion_estacion, "estacion", pide)
                trazar_servicio(x, tarea(lote[0]["articulo"], bebidas), tt, dur, len(lote))
                ev(tt + dur, "lista", (lote, x))
            if op and libres["barra"] and not cola and cafe.solicita(tt):
                lp=op["lote"]
                g=lp["gramos_taza"]*lp["tazas"]
                x=libres["barra"][0]
                if stock["cafe_g"]>=g and tt+lp["trabajo_s"]<=x["fin"] and tt+lp["trabajo_s"]+lp["coccion_s"]<cierra:
                    libres["barra"].pop(0)
                    stock["cafe_g"]-=g
                    consumo["cafe_g"]+=g
                    cafe.iniciar()
                    trazar_servicio(x, "preparar_lote", tt, lp["trabajo_s"], lp["tazas"])
                    x["ocupado"]=tt+lp["trabajo_s"]
                    ev(x["ocupado"],"fin_auxiliar",x)
                    ev(x["ocupado"]+lp["coccion_s"],"lote_listo",None)
            trabajo_auxiliar(tt, False)

        while Q:
            tt, _, que, z = heapq.heappop(Q)
            if que == "llega":
                v = V[z] = {"dia": fs, "persona": z, "llega": tt, "resultado": "", "ticket": "", "atiende": None, "paga": None, "entrega": None, "espera_min": None}
                if op: v.update(prefiere_lote=False,orientado=False,adelantamientos=0,espera_percibida_min=None)
                if local:
                    local.entrar(z, tt, v)
                    if v["resultado"]:
                        continue
                    if v["canal"] == "delivery":
                        v["atiende"] = tt
                        ev(tt, "cobrado", (z, {"persona":"APP", "activo":False}))
                        continue
                formados = sum(not V[i]["resultado"] for i in fila)
                estima = (formados * pc["puerta_caja_s"] / max(1, len([x for x in turnos if x["activo"] and x["puesto"] == "caja"])) ** pc["puerta_ajusta_cajeros"] + len(cola) * pc["puerta_barra_s"]) / 60
                if op:
                    lp=op["lote"]
                    b=bebidas[min(int(np.searchsorted(P["gusto"][z],gusto[z])),6)]
                    v["prefiere_lote"]=bool(lp["activo"] and b in ("americano","espresso") and opcion[z]<lp["sustitucion"] and cafe.disponible(tt))
                    if v["prefiere_lote"] and lp["anuncio"]=="puerta":
                        estima=max(0,estima-len(cola)*pc["puerta_barra_s"]/60)+lp["servir_s"]/60
                if estima > P["paciencia"][z] * ruido[z] * pc["umbral_puerta"]:
                    v.update(resultado="no_se_formo", espera_min=estima)
                    if local:
                        local.terminar(z, tt, v)
                else:
                    fila.append(z)
                    if op:
                        o=op["orientacion"]
                        disponibles=libres[o["puesto"]]
                        if o["activo"] and formados and disponibles and o["inicio"]*3600<=tt<o["fin"]*3600:
                            x=disponibles[0]
                            if tt+o["trabajo_s"]<=x["fin"]:
                                disponibles.pop(0)
                                x["ocupado"]=tt+o["trabajo_s"]
                                orientacion_s+=o["trabajo_s"]
                                trazar_servicio(x, "orientacion", tt, o["trabajo_s"])
                                ev(x["ocupado"],"fin_orientacion",(z,x))
                    ev(tt + P["paciencia"][z] * 60 * ruido[z] * pc["umbral_abandono"], "harto", z)
            elif que == "harto":
                if not V[z]["resultado"] and V[z]["atiende"] is None:
                    V[z].update(resultado="abandono", espera_min=(tt - V[z]["llega"]) / 60)
                    if local:
                        local.terminar(z, tt, V[z])
            elif que == "cobrado":
                i, x = z
                if aprender and x["persona"] != "APP":
                    aprender.practicar(x["persona"], "cobro", segundos=tt-V[i]["atiende"])
                if financiero:
                    reserva = stock.copy(), consumo.copy(), ventas_pan.copy()
                arts = cobrar(tt, i)
                medio = "app" if x["persona"]=="APP" else "tarjeta" if paga[i]<.68 else "efectivo"
                if financiero and arts:
                    intentos, medio = pagos.intentar(condiciones, rng_pago, V[i], tt,
                        sum(precio[a] for a in arts)*100, afinidad[i])
                    movimientos.extend(intentos)
                    if medio is None:
                        stock, consumo, ventas_pan = reserva
                        arts = []
                servicio_lote=False
                if arts:
                    num += 1
                    tk = f"T{num:06d}"
                    if financiero:
                        for intento in intentos:
                            intento["ticket_id"] = tk
                    if real and cfg.get("traza_visor") and financiero:
                        V[i]["cafe_g"] = consumo["cafe_g"] - reserva[1]["cafe_g"]
                    V[i].update(resultado="compro", ticket=tk, paga=tt, pend=0)
                    for a in arts:
                        if real:
                            R["lineas"].append((fs, tk, tt, a, precio[a], medio, int(P["id"][i]) if P["socio"][i] else None, x["persona"]))
                        if a == "cafe_del_dia":
                            cafe.vender(tt)
                            V[i]["pend"]+=1
                            servicio_lote=True
                            dur=op["lote"]["servir_s"]
                            servicio_lote_s+=dur
                            trazar_servicio(x, "servir_lote", tt, dur)
                            x["ocupado"]=tt+dur
                            ev(tt+dur,"lista",([dict(dia=fs,ticket=tk,articulo=a,persona=i,emite=tt,inicio=tt,barista=x["persona"])],x))
                        elif a in bebidas or (perfil and perfil["segundos_comida"]):
                            V[i]["pend"] += 1
                            cola.append({"dia": fs, "ticket": tk, "articulo": a, "persona": i, "emite": tt})
                    if not V[i]["pend"]:
                        V[i].update(entrega=tt, espera_min=(tt - V[i]["llega"]) / 60)
                else:
                    V[i].update(resultado="cancelado" if medio is None else "sin_producto", espera_min=(tt - V[i]["llega"]) / 60)
                if local and V[i]["espera_min"] is not None:
                    local.terminar(i, tt, V[i])
                if x["activo"] and not servicio_lote:
                    libres[x["puesto"]].append(x)
            elif que == "fin_orientacion":
                i,x=z
                if not V[i]["resultado"] and V[i]["atiende"] is None:
                    V[i]["orientado"]=True
                    orientados+=1
                if x["activo"]: libres[x["puesto"]].append(x)
            elif que == "fin_auxiliar":
                if z["activo"]: libres[z["puesto"]].append(z)
            elif que == "lote_listo":
                cafe.listo(tt)
            elif que == "estacion":
                est_libres += z
            elif que == "falla":
                est_libres -= 1
            elif que == "pausa":
                # Con compañía se va completo; a solas, sólo si no hay nadie esperando y por ratos de diez minutos.
                solo = not any(o["activo"] and o is not z and o["puesto"] == z["puesto"] for o in turnos)
                if z["activo"] and tt < z["fin"] - 1800 and z["pausa"] > 0:
                    if z not in libres[z["puesto"]] or (solo and (fila or cola)):
                        ev(tt + 60, "pausa", z)
                    else:
                        dura = min(z["pausa"], 600) if solo else z["pausa"]
                        libres[z["puesto"]].remove(z)
                        z["activo"], z["pausa"] = False, z["pausa"] - dura
                        z["carga"] = 0.
                        z["descansado"] = z.get("descansado", 0) + dura
                        z["regresa"] = tt + dura
                        ev(tt + dura, "fin_pausa", z)
            elif que == "fin_pausa":
                # Si la pausa se interrumpió, su final programado ya no cuenta.
                if "salio" not in z and not z["activo"] and tt >= z["regresa"]:
                    z["activo"] = True
                    libres[z["puesto"]].append(z)
                    if z["pausa"] > 0:
                        ev(tt + 300, "pausa", z)
            elif que == "lista":
                lote, x = z
                if aprender and lote[0]["articulo"] != "cafe_del_dia":
                    aprender.practicar(x["persona"], tarea(lote[0]["articulo"], bebidas),
                                       len(lote), (tt-lote[0]["inicio"])/len(lote))
                if repite is not None:
                    for b in list(lote):
                        if b["articulo"] in bebidas and repite[b["persona"]] < varia["rehacer"]["prob"] and not V[b["persona"]].get("rehecha") and hay(b["articulo"], b["persona"]):
                            V[b["persona"]]["rehecha"] = True
                            for k, q in receta(b["articulo"], b["persona"]).items():
                                usa = min(stock[k], q)
                                stock[k] -= usa
                                consumo[k] += usa
                            lote.remove(b)
                            cola.appendleft({k: b[k] for k in ("dia", "ticket", "articulo", "persona", "emite")})
                            if real: R["incidentes"].append(dict(fecha=fs, segundo=round(tt), minutos=0, que="bebida rehecha"))
                for b in lote:
                    if condicion and menu[b["articulo"]][2]:
                        expuestos.add(b["persona"])
                    b["lista"] = tt
                    if real:
                        if b["articulo"] in bebidas or b["articulo"]=="cafe_del_dia":
                            R["bebidas"].append(b)
                    v = V[b["persona"]]
                    v["pend"] -= 1
                    if not v["pend"]:
                        v.update(entrega=tt, espera_min=(tt - v["llega"]) / 60)
                        if local:
                            local.terminar(b["persona"], tt, v)
                if x["activo"]:
                    libres[x["puesto"]].append(x)
            elif que == "formacion":
                tutor, alumno, registro = z
                libre = max(tt, tutor.get("ocupado", 0), alumno.get("ocupado", 0))
                hasta = libre + 60*registro["minutos"]
                if hasta >= min(tutor["fin"], alumno["fin"]):
                    continue
                if libre > tt or any(x not in libres[x["puesto"]] for x in (tutor, alumno)):
                    ev(libre + .001, "formacion", z)
                    continue
                for x in (tutor, alumno):
                    libres[x["puesto"]].remove(x)
                    x["activo"] = False
                    trazar_servicio(x, "formacion", tt, hasta-tt)
                ev(hasta, "fin_formacion", z)
            elif que == "fin_formacion":
                tutor, alumno, registro = z
                for x in (tutor, alumno):
                    x["activo"] = True
                    libres[x["puesto"]].append(x)
                aprender.practicar(alumno["persona"], registro["tarea"], registro["minutos"])
                registro["realizada"] = True
            elif que == "cambia":
                trabajador, destino = z
                origen = libres[trabajador["puesto"]]
                if trabajador in origen:
                    origen.remove(trabajador)
                    libres[destino].append(trabajador)
                # Si está ocupado, se incorpora al destino al terminar la tarea.
                trabajador.setdefault("tramos", []).append((trabajador.get("desde", trabajador["ini"]), tt, trabajador["puesto"]))
                trabajador["desde"] = tt
                trabajador["puesto"] = destino
            elif que == "entra":
                z["activo"] = True
                libres[z["puesto"]].append(z)
            elif que == "sale":
                # nadie deja el puesto vacío con trabajo pendiente: el último se queda hasta terminar
                otros = any(o["activo"] and o is not z and o["puesto"] == z["puesto"] for o in turnos)
                if not otros and tt < cierra + 7200 and (fila or cola or any(e[2] in ("llega", "cobrado", "lista") for e in Q)):
                    ev(tt + 60, "sale", z)
                else:
                    z["activo"], z["salio"] = False, tt
                    if z in libres[z["puesto"]]:
                        libres[z["puesto"]].remove(z)
            elif que == "foto" and (real or local):
                esperando = sum(not V[i]["resultado"] for i in fila)
                if real:
                    R["fila"].append((fs, z, esperando, len(cola)))
                if local:
                    local.foto(fs, tt, esperando, len(cola))
            avanzar(tt)
        if aprender:
            aprender.cerrar()
        if local:
            if real:
                R["salon"].extend(local.fotos)
                R["envios"].extend(local.envios)
                R["gestion"].append(local.cierre_dia(fs, turnos, R["lineas"][inicio_lineas:], V.values(), refuerzo))
            # Solo información pasada. El apoyo llega en la apertura siguiente.
            pico = max(x["fila"] for x in local.fotos[:36])
            refuerzo = params["adaptar"] and pico >= params["umbral_fila"]
        if varia and any(not v["resultado"] or v["espera_min"] is None or
                         (v["resultado"] == "compro" and v["entrega"] is None) for v in V.values()):
            raise CambioInvalido(f"{fs}: quedan visitas sin desenlace; el escenario no admite cierre sin cobertura operativa")
        if op:
            # Sólo comparaciones observables entre compras presenciales; no se presume FIFO en barra.
            presenciales=[v for v in V.values() if v["resultado"]=="compro" and v["canal"]!="delivery"]
            for v in presenciales:
                if visibilidad[v["persona"]]<op["justicia"]["visibilidad"]:
                    v["adelantamientos"]=sum(v["paga"]<o["paga"] and o["entrega"]<v["entrega"] for o in presenciales)
            for v in V.values():
                v["espera_percibida_min"]=max(0,v["espera_min"]-(op["orientacion"]["alivio_percibido_min"] if v["orientado"] and v["resultado"]=="compro" else 0)+min(3,v["adelantamientos"])*op["justicia"]["penalizacion_min"])
        # --- memoria y hábito ---
        if entorno is not None and real:
            entorno.cerrar(fs, V, local)
        if mecanismos["habito"]:
            hab *= (1 - pc["olvido_habito_diario"] * urban["persistencia_habito"]) if urban else (1 - pc["olvido_habito_diario"])
        compra_hoy = np.zeros(n, bool)
        idos = np.array(list(V), int)
        if len(idos):
            esp = np.array([v["espera_min"] for v in V.values()])
            res = [v["resultado"] for v in V.values()]
            tolerancia = P["paciencia"][idos]
            if local:
                tolerancia = tolerancia + np.array([params["viaje"] if v["canal"] == "delivery" else 0 for v in V.values()])
            total = esp + np.array([v["viaje_min"] for v in V.values()]) if local else esp
            ok = np.array([x == "compro" for x in res]) & (total <= tolerancia)
            percibida = np.array([v["espera_percibida_min"] for v in V.values()]) if op else esp
            recordar(mem, idos, percibida, res, P["vinculos"], cfg["boca_a_boca"] * pc["peso_boca_relativo"], mecanismos, actualiza=pc["actualiza_memoria"])
            calidad_visita = calidad_hoy
            if condicion and pd["perdida_calidad_max"]:
                calidad_visita = np.array([calidad_hoy * condicion.factor_calidad(i in expuestos)
                                          for i in idos])
            if mecanismos["habito"]:
                hab[idos] = np.where(ok, hab[idos] + pc["aprende_habito_bueno"] * (1 - hab[idos]) * calidad_visita, hab[idos] * pc["retiene_habito_malo"])
            compras = np.array([x == "compro" for x in res])
            bebio = idos[compras]
            calidad_compra = calidad_visita[compras] if isinstance(calidad_visita, np.ndarray) else calidad_visita
            cal[bebio] += pc["actualiza_calidad"] * (calidad_compra - cal[bebio])
            compra_hoy[bebio] = True
        if pu is not None:
            pedidas=faltantes=ofertas=sustituidas=omitidas=pagadas=0
            for i,(tt,lineas) in experiencias_surtido.items():
                nivel=float(desconfianza[i])
                dolor=eleccion.severidad(lineas,float(compromiso[i]),pu)
                desconfianza[i]=eleccion.actualizar(nivel,dolor,pu)
                pagado=V[i]["resultado"]=="compro"
                n_p=len(lineas)
                n_f=sum(x["elegido"]!=x["solicitado"] for x in lineas)
                n_o=sum(x["ofrecido"] is not None for x in lineas)
                n_s=sum(x["elegido"] is not None and x["elegido"]!=x["solicitado"] for x in lineas)
                n_m=sum(x["elegido"] is None for x in lineas)
                pedidas+=n_p; faltantes+=n_f; ofertas+=n_o; sustituidas+=n_s; omitidas+=n_m
                pagadas+=n_s if pagado else 0
                assert n_f==n_s+n_m and 0<=desconfianza[i]<=1
                if real:
                    id_cliente=int(P["id"][i])
                    R["surtido_real"].extend(dict(fecha=fs,segundo=tt,cliente=id_cliente,
                         canal=V[i]["canal"],orden=j,pagado=pagado,**x) for j,x in enumerate(lineas))
                    R["experiencia_surtido_real"].append(dict(fecha=fs,segundo=tt,cliente=id_cliente,
                         canal=V[i]["canal"],pedidas=n_p,faltantes=n_f,ofertas=n_o,
                         sustituidas=n_s,omitidas=n_m,pago_observado=pagado,
                         compromiso=float(compromiso[i]),severidad=dolor,
                         desconfianza_inicio=nivel,desconfianza_fin=float(desconfianza[i]),
                         primer_articulo=lineas[0]["solicitado"] if lineas else "",
                         agotados=";".join(x["solicitado"] for x in lineas if x["elegido"]!=x["solicitado"])))
            if real:
                R["surtido_diario"].append(dict(fecha=fs,pedidas=pedidas,faltantes=faltantes,
                     ofertas=ofertas,sustituidas=sustituidas,omitidas=omitidas,sustituciones_pagadas=pagadas,
                     desconfianza_media=float(desconfianza.mean()),
                     poblacion_con_desconfianza=int((desconfianza>0.01).sum())))
        compras28.append(compra_hoy)
        # --- cierre: merma, conteo y pedidos ---
        merma = dict.fromkeys(stock, 0.0)
        merma_lote = 0.
        if op:
            cafe.cierre()
            deuda.comprobar()
            if condicion:
                q_espresso = condicion.factor_calidad(True)
                fila_condicion = condicion.cerrar(extracciones, deuda.hecha["mantenimiento"])
                if real:
                    R["condicion_real"].append(dict(fecha=fs, **fila_condicion,
                        deuda_mantenimiento_s=deuda.pendiente["mantenimiento"],
                        extra_estacion_s=extra_maquina_s, grupos_espresso=len(expuestos),
                        factor_calidad_espresso=q_espresso))
            merma_lote=cafe.merma*op["lote"]["gramos_taza"]
            if ajuste and cafe.producidas: ajuste.h.append((cafe.producidas, cafe.merma))
            consumo["cafe_g"]-=merma_lote
            if real:
                R["operacion"].append(dict(fecha=fs,tazas_preparadas=cafe.producidas,tazas_vendidas=cafe.vendidas,tazas_merma=cafe.merma,segundos_preparar=cafe.trabajo_s,segundos_servir=servicio_lote_s,orientados=orientados,segundos_orientar=orientacion_s,adelantamientos=sum(v["adelantamientos"] for v in V.values()),**{f"{k}_{campo}_s":v for campo,datos in (("inicio",deuda.inicial),("entrada",deuda.entrada),("hecha",deuda.hecha),("pendiente",deuda.pendiente)) for k,v in datos.items()}))
        rm = azar(s, d, 4)
        for k in stock:
            if k in pan:
                merma[k] = stock[k]
                vendido_pan[k].append(max(5, ventas_pan[k]))
            elif k in ("leche_ml", "avena_ml", "cafe_g"):
                u = float(rm.beta(1.2, 60))
                if k not in lotes:
                    merma[k] = stock[k]*u
            stock[k] -= merma[k]
            if k in lotes:
                # Consumo neto tras posibles anulaciones; no hay entradas intradía.
                lotes[k].consumir(apertura[k]+entra[k]-caducada[k]-stock[k])
                assert abs(lotes[k].total-stock[k]) < 1e-5
                merma[k] += caducada[k]
            if k in insumos:
                punto, meta, plazo = insumos[k]
                falla = [c for c in vigentes(cfg, f, "proveedor") if c["insumo"] == k]
                pendiente = sum(x[2] for x in en_camino if x[1] == k)
                if pa:
                    pedido = abasto.pedir(stock[k],pendiente,punto*politica_abasto["punto_factor"],meta*politica_abasto["meta_factor"])
                    if pedido:
                        surtido = round(pedido*falla[0]["surtido"]) if falla else pedido
                        demora = falla[0].get("retraso",0) if falla else 0
                        en_camino.append((d+plazo+demora,k,surtido))
                        if real:
                            R["pedidos_insumos"].append(dict(fecha=fs,insumo=k,cantidad=pedido,
                                cantidad_confirmada=surtido, fecha_prevista=(f+timedelta(days=plazo)).isoformat()))
                elif stock[k] + pendiente < punto:
                    pide = meta-stock[k]
                    if falla:
                        pide, plazo = pide*falla[0]["surtido"], plazo+falla[0].get("retraso",0)
                    en_camino.append((d+plazo,k,round(pide)))
            if pa and real:
                R["abasto_real"].append(dict(fecha=fs,insumo=k,caducada=caducada[k],
                    en_camino=sum(x[2] for x in en_camino if x[1]==k),saldo=stock[k],
                    lotes=len(lotes[k].lotes) if k in lotes else None))
            if k=="cafe_g": merma[k]+=merma_lote
            if real:
                R["inventario"].append((fs, k, apertura[k], entra[k], consumo[k], merma[k], stock[k]))
        if real:
            if perfil:
                barrio.costear(R["gestion"][-1], perfil, R["inventario"][-len(stock):],
                               R["lineas"][inicio_lineas:])
                if op and op["lote"]["activo"]:
                    g=R["gestion"][-1]
                    g["fijo"]+=op["lote"]["costo_dia"]
                    g["margen"]-=op["lote"]["costo_dia"]
            if financiero:
                g = R["gestion"][-1]
                g["abono_app_centavos"] = round(100*(g["ventas_app"]-g["gastos_app"]+
                                                     len(local.envios)*params["empaque"]))
                pagos.cerrar(condiciones, rng_cierre, g, movimientos, V.values())
                R["movimientos"].extend(movimientos)
            for v in V.values():
                v.pop("pend", None)
                v.pop("rehecha", None)
                if varia:
                    v["cliente"] = int(P["id"][v["persona"]])
                v["tipo_persona"] = TIPOS[t[v["persona"]]]
                R["visitas"].append(v)
            for x in turnos:
                ultimo = (x.get("desde", x["ini"]), x["salio"], x["puesto"])
                R["turnos"].extend((fs, x["persona"], puesto, a, b)
                                   for a, b, puesto in x.get("tramos", []) + [ultimo] if b > a)
            R["dias"].append({"fecha": fs, "festivo": festivo, "lluvia_mm": lluvia, "temp_max": temp, "precio": {k:v for k,v in precio.items() if k!="cafe_del_dia" or op["lote"]["activo"]},
                              "recurrentes": int((np.sum(compras28, 0) >= 4).sum()),
                              "espera_recordada_min": float(mem[hab > .1].mean()), "habito_medio": float(hab.mean())})
            if vive:
                R["incidentes"].extend(dict(fecha=fs, segundo=0, minutos=round(x.get("descansado", 0)/60, 1), que="pausa " + x["persona"]) for x in turnos if "pausa" in x)
    return R
