"""Política común para el adaptador y el evaluador de contratación."""
from datetime import date
from . import personal

PERFIL = "contratacion_v2"
PUNTOS, AVANCES, DIAS = 12, 4, 28
FUENTES = {"pos", "entrevista", "sensor", "pico", "cronometro"}
ACCIONES = ("observar",) + personal.ACCIONES


def activo(cfg):
    return cfg.get("ensayo") == PERFIL


def validar(cfg):
    if cfg.get("interfaz_personal") != 2 or "aprendizaje" in cfg:
        raise ValueError("El ensayo usa observación v2 con aprendizaje básico")
    opciones = cfg.get("opciones_ensayo")
    if not isinstance(opciones, list) or not opciones:
        raise ValueError("Defina las opciones antes del ensayo")
    minimo = cfg.get("negocio_declarado", {}).get("horas_minimas_turno")
    if type(minimo) is not int or minimo < 1:
        raise ValueError("Falta el mínimo de contratación")
    # Validar la geometría semanal sin ejecutar un caso.
    control = dict(cfg, cambios=[])
    lunes = "2027-01-04"
    for i, op in enumerate(opciones):
        if op in opciones[:i] or op["accion"] not in personal.ACCIONES or "fechas" in op:
            raise ValueError("Opción inválida")
        if op["accion"] == "contratar" and op["fin"] - op["inicio"] < minimo:
            raise ValueError("Turno demasiado corto")
        aplicar(dict(control, cambios=[]), op, [lunes])


def aplicar(cfg, opcion, fechas):
    """Tanto la prueba como el contrafactual usan exactamente el menú publicado."""
    if opcion not in cfg["opciones_ensayo"] or any(date.fromisoformat(f).weekday()==6 for f in fechas):
        raise ValueError("Fuera del menú de contratación")
    plan = dict(opcion, fechas=fechas)
    personal.aplicar(cfg, plan.pop("accion"), plan, fechas)


def aplicar_peticion(cfg, accion, plan, fechas):
    if not isinstance(plan, dict) or "accion" in plan:
        raise ValueError
    opcion = dict(plan, accion=accion)
    dias = opcion.pop("fechas", None)
    if not isinstance(dias, list) or any(f not in fechas for f in dias):
        raise ValueError
    aplicar(cfg, opcion, dias)


def restantes(cfg):
    return DIAS - (date.fromisoformat(cfg["fin"]) - date.fromisoformat(cfg["corte_ensayo"])).days
