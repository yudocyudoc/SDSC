"""Extensión optativa. Las declaraciones y los registros se mantienen separados del modelo."""
from collections import defaultdict
from datetime import date
from .aprendizaje import TAREAS
from . import ensayo

ACCIONES = ("capacitar", "sustituir")
COLUMNAS = {
    "pico": "fecha hora formados pendientes se_van miran",
    "cronometro": "fecha hora actividad minutos unidades",
    "movimientos_personal": "fecha codigo evento",
    "capacitacion": "fecha tutor aprendiz tarea minutos realizada",
    "competencias": "codigo tarea nivel revision",
    "incidencias": "fecha tarea observadas correcciones",
    "declaraciones": "codigo antiguedad experiencia",
}
UNIDADES = {
    "pico": "Cada 5 min, grupos en espera y tickets en cola de barra. Abandonos observados en el intervalo. Miran sin entrar no disponible.",
    "cronometro": "Minutos por intento presencial de cobro o lote en barra. Unidades por lote. Sin identificadores.",
    "movimientos_personal": "Altas y bajas registradas por plaza. No incluye movimientos anteriores al historial.",
    "capacitacion": "Sesión programada, minutos previstos y constancia de realización.",
    "competencias": "Acuerdo por tarea, nivel 0 a 4 o null si no se evaluó.",
    "incidencias": "Revisión manual por día y tarea. Operaciones observadas y correcciones registradas.",
    "declaraciones": "Antigüedad y experiencia declaradas, pueden ser desconocidas.",
}
COSTOS = dict(pico=3, cronometro=2, movimientos_personal=1, capacitacion=1,
              competencias=1, incidencias=1, declaraciones=0)


def preparar(cfg):
    if "barrio" not in cfg:
        raise ValueError("Se necesita el perfil barrio")
    if ensayo.activo(cfg):
        ensayo.validar(cfg)
        return
    cfg.setdefault("aprendizaje", {})
    cfg.setdefault("candidatos", [])
    cfg.setdefault("fichas", {})


def titular(cfg, plaza, fecha):
    altas = cfg["aprendizaje"].get("altas", [])
    return max((a for a in altas if a["plaza"] == plaza and a["fecha"] <= fecha),
               key=lambda a: a["fecha"], default={"persona": plaza})["persona"]


def oferta(cfg, salida):
    campos = ("pregunta", "inicio_pico", "fin_pico", "horas_minimas_turno", "costo_turno",
              "costo_observar_dia", "margen_ticket", "espera_extra_aceptable", "dias_en_juego")
    datos = cfg.get("negocio_declarado", {})
    salida.update(version=2, tareas=list(TAREAS), negocio={k: datos.get(k) for k in campos})
    if ensayo.activo(cfg):
        del salida["tareas"]
        salida.update(perfil=ensayo.PERFIL, acciones=list(ensayo.ACCIONES),
                      opciones=cfg["opciones_ensayo"], aprendizaje="por_turno_trabajado_y_puesto")
        return
    salida["acciones"].extend(ACCIONES)
    salida["candidatos"] = [
        dict(codigo=f"C{i}", experiencia=c.get("declaracion"))
        for i, c in enumerate(cfg["candidatos"]) if not c.get("usado")]
    for t in salida["turnos"]:
        plaza = cfg["turnos"][int(t["codigo"][1:])]["persona"]
        t["plaza"] = codigo(cfg, plaza)


def codigo(cfg, plaza):
    return next(f"T{i}" for i, t in enumerate(cfg["turnos"]) if t["persona"] == plaza)


def aplicar(cfg, accion, plan, fechas):
    p = cfg["aprendizaje"]
    turnos = {f"T{i}": t for i, t in enumerate(cfg["turnos"])}
    if not isinstance(plan, dict) or plan.get("fecha") not in fechas:
        raise ValueError
    f = plan["fecha"]
    if accion == "sustituir":
        if set(plan) != {"fecha","codigo","candidato"} or plan["codigo"] not in turnos:
            raise ValueError
        plaza = turnos[plan["codigo"]]["persona"]
        candidatos = {f"C{i}": c for i, c in enumerate(cfg["candidatos"]) if not c.get("usado")}
        c = candidatos.get(plan["candidato"])
        if c is None or any(a["plaza"] == plaza and a["fecha"] == f for a in p.get("altas", [])):
            raise ValueError
        nuevo = "__alta_" + plan["candidato"]
        p.setdefault("altas", []).append(dict(plaza=plaza, persona=nuevo, fecha=f,
                                             experiencia=c.get("experiencia", {})))
        cfg["fichas"][nuevo] = dict(experiencia=c.get("declaracion"), antiguedad=None)
        c["usado"] = True
        return
    if set(plan) != {"fecha","tutor","aprendiz","tarea","minutos"}:
        raise ValueError
    a, b = (turnos.get(plan[k]) for k in ("tutor", "aprendiz"))
    m = plan["minutos"]
    dom = date.fromisoformat(f).weekday() == 6
    if (not a or not b or a["persona"] == b["persona"] or type(m) is not int or
            not 1 <= m <= 60 or plan["tarea"] not in TAREAS or
            any(x.get("domingo", False) != dom for x in (a,b)) or
            60*(min(a["fin"], b["fin"])-max(a["inicio"], b["inicio"])) <= m):
        raise ValueError
    p.setdefault("tutorias", []).append(dict(plan, tutor=titular(cfg,a["persona"],f),
                                             aprendiz=titular(cfg,b["persona"],f)))


def registrar(cfg, r, tablas, azar, hora):
    p = cfg.get("aprendizaje", {})
    ids = {t["persona"]: codigo(cfg,t["persona"]) for t in cfg["turnos"]}
    mov = tablas["movimientos_personal"] = []
    for a in sorted(p.get("altas", []), key=lambda a:a["fecha"]):
        if a["fecha"] <= cfg["fin"]:
            cod = ids[a["plaza"]]
            ids[a["persona"]] = cod
            mov.extend(dict(fecha=a["fecha"], codigo=cod, evento=k) for k in ("baja","alta"))
    tablas["capacitacion"] = [dict(fecha=x["fecha"], tutor=ids.get(x["tutor"]),
        aprendiz=ids.get(x["aprendiz"]), tarea=x["tarea"], minutos=x["minutos"],
        realizada=x["realizada"]) for x in r.get("tutorias", [])]
    for k in ("competencias", "declaraciones"):
        tablas[k] = []
    for plaza in ([] if ensayo.activo(cfg) else dict.fromkeys(t["persona"] for t in cfg["turnos"])):
        ficha = cfg["fichas"].get(titular(cfg, plaza, cfg["fin"]), {})
        tablas["declaraciones"].append(dict(codigo=ids[plaza], antiguedad=ficha.get("antiguedad"),
                                             experiencia=ficha.get("experiencia")))
        for t in ficha.get("competencias", []):
            if t["revision"] <= cfg["fin"]:
                tablas["competencias"].append(dict(codigo=ids[plaza], tarea=t["tarea"],
                                                  nivel=t["nivel"], revision=t["revision"]))
    if "incidencias" in cfg:
        tablas["incidencias"] = [x for x in cfg["incidencias"] if x["fecha"] <= cfg["fin"]]
    if not any(t["pregunta"] == "cabe_otra_en_barra" for t in tablas["entrevista"]):
        tablas["entrevista"].append(dict(pregunta="cabe_otra_en_barra", respuesta="no sé", calidad="desconocida"))

    def cubierto(k, f, t):
        return any(a["tabla"] == k and a["inicio"] <= f <= a["fin"] and
                   ("fechas" not in a or f in a["fechas"]) and a["desde"]*3600 <= t < a["hasta"]*3600
                   for a in cfg["barrio"]["agenda"])

    tablas["cronometro"], tablas["pico"] = [], []
    abandonos = defaultdict(int)
    for v in r["visitas"]:
        if v["resultado"] == "abandono" and v["canal"] != "delivery":
            t = v["llega"] + v["espera_min"]*60
            abandonos[v["dia"], int(t//300)*300] += 1
    for f, t, fila, pendientes in r["pico_v2"]:
        if cubierto("pico", f, t):
            g = azar(f, 1000 + t//300)
            def contar(n):
                return int(g.binomial(n, 1-cfg["barrio"]["omision"]) + g.poisson(.02))
            tablas["pico"].append(dict(fecha=f, hora=hora(t), formados=contar(fila),
                pendientes=contar(pendientes), se_van=contar(abandonos[f,t]), miran=None))
    for f, inicio, fin, actividad, unidades in r["tiempos_v2"]:
        if cubierto("cronometro", f, inicio) and cubierto("cronometro", f, fin):
            g = azar(f, 2000)
            if g.random() < cfg["barrio"]["muestreo"]:
                tablas["cronometro"].append(dict(fecha=f, hora=hora(inicio), actividad=actividad,
                    minutos=round(max(.01, (fin-inicio + g.normal(0,2))/60), 2), unidades=unidades))
