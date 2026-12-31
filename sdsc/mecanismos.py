"""Controles del evaluador. El historial común se forma antes del día cero."""

NOMBRES = ("espera", "habito", "boca", "refuerzo")


def controles(cfg):
    cambios = cfg.get("mecanismos", {})
    if not isinstance(cambios, dict) or set(cambios) - set(NOMBRES) or any(
            type(v) is not bool for v in cambios.values()):
        raise ValueError("mecanismos requiere interruptores booleanos conocidos")
    return dict.fromkeys(NOMBRES, True) | cambios


def semilla_dia(cfg, fecha):
    """Renueva el azar diario sin reemplazar a la población al intervenir."""
    base = cfg["semilla"]
    if "semillas" in cfg:
        from .variacion import Semillas
        base = Semillas(base, cfg["semillas"])
    return cfg.get("innovaciones", {}).get(fecha.isoformat(), base)


def recordar(mem, ids, esperas, resultados, vinculos, peso, controles, *, actualiza=.3):
    # Sin mesa no hubo una experiencia de espera en caja que aprender o comunicar.
    validos = [r != "sin_mesa" for r in resultados]
    ids, esperas = ids[validos], esperas[validos]
    if controles["espera"]:
        mem[ids] += actualiza * (esperas - mem[ids])
    if controles["boca"]:
        for i, e in zip(ids, esperas):
            a = vinculos[i]
            mem[a] += peso * (e - mem[a])
