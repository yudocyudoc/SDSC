"""Contrato de plantilla prospectiva. Los códigos designan turnos, no trabajadores."""
from datetime import date
from .mundo import horario, vigentes, revisar_plan

ACCIONES = ("contratar", "mover_turno", "reasignar")


def oferta(cfg):
    return dict(acciones=list(ACCIONES), salario_hora_mxn=cfg["local"]["salario_hora"],
                turnos=[dict(codigo=f"T{i}", puesto=t["puesto"], inicio=t["inicio"],
                             fin=t["fin"], domingo=t.get("domingo", False))
                        for i, t in enumerate(cfg["turnos"])])


def aplicar(cfg, accion, plan, fechas):
    claves = {"fechas", "inicio", "fin", "puesto"}
    if accion != "contratar":
        claves.add("codigo")
    if not isinstance(plan, dict) or set(plan) != claves:
        raise ValueError
    dias, a, b, puesto = (plan[k] for k in ("fechas", "inicio", "fin", "puesto"))
    if (not isinstance(dias, list) or not dias or any(f not in fechas for f in dias)
            or len(set(dias)) != len(dias) or puesto not in ("caja", "barra")
            or type(a) is not int or type(b) is not int or a >= b):
        raise ValueError
    for f in sorted(dias):
        dia = date.fromisoformat(f)
        dom = dia.weekday() == 6
        abre, cierra = (x / 3600 for x in horario(dia))
        if not abre <= a < b <= cierra or vigentes(cfg, dia, "plantilla"):
            raise ValueError
        activos = {f"T{i}": t for i, t in enumerate(cfg["turnos"]) if t.get("domingo", False) == dom}
        cambio = dict(tipo="plantilla", desde=f, hasta=f)
        if accion == "contratar":
            nuevo = dict(persona="__extra__", inicio=a, fin=b, puesto=puesto, domingo=dom)
            cambio["agregar"] = [nuevo]
        else:
            t = activos.get(plan["codigo"])
            if not t:
                raise ValueError
            otros = [o for o in activos.values() if o is not t]
            if accion == "mover_turno":
                if b-a != t["fin"]-t["inicio"] or a == t["inicio"]:
                    raise ValueError
                nuevo = dict(t, inicio=a, fin=b, puesto=puesto)
                revisar_plan(otros + [nuevo])
                cambio.update(quitar=[t["persona"]], agregar=[nuevo])
                if any(o["persona"] == t["persona"] for o in otros):
                    raise ValueError
                lo, hi = t["inicio"], t["fin"]
            else:
                if puesto == t["puesto"] or not t["inicio"] <= a < b <= t["fin"]:
                    raise ValueError
                lo, hi = a, b
                cambio["relevo"] = dict(persona=t["persona"], inicio=a, fin=b, puesto=puesto)
            # Garantizar cobertura continua del tramo retirado, incluso si hay ausencias.
            cubre = [o for o in otros if o["puesto"] == t["puesto"] and
                     o["inicio"] <= lo and o["fin"] >= hi]
            if not cubre:
                raise ValueError
            cambio["respaldo"] = cubre[0]["persona"]
        cfg["cambios"].append(cambio)
