"""Resumen posterior a la entrega de todas las respuestas. No exponer en la API."""
from collections import Counter
from statistics import mean
from . import ensayo
from .evaluar_personal import calificar, calendario, REPETICIONES

ESTRATEGIAS = ("buffalo", "regla", "mantener")


def recursos(c, estado):
    """Contar fechas transcurridas sin duplicar fuentes simultáneas."""
    dias = calendario(c)
    limite = estado["cfg"]["fin"]
    cubiertos = set()
    fuentes, pruebas = [], []
    for evento in estado["eventos"]:
        if "accion" in evento:
            if evento["accion"] != "observar":
                pruebas.append({k:evento[k] for k in ("accion","plan","desde","hasta")})
            continue
        tabla = evento["tabla"]
        fuentes.append(tabla)
        if tabla in ("pico","cronometro"):
            from datetime import date
            for f in dias:
                if (evento["inicio"] <= f <= min(limite,evento["fin"])
                        and ("fechas" not in evento or f in evento["fechas"])
                        and (date.fromisoformat(f).weekday()!=6 or
                             (evento["desde"]<15 and evento["hasta"]>8))):
                    cubiertos.add(f)
    return dict(fuentes_habilitadas=fuentes, pruebas=pruebas,
                puntos=ensayo.PUNTOS-estado["saldo"], dias=sum(f<=limite for f in dias),
                dias_observados=len(cubiertos),
                observacion_mxn=len(cubiertos)*c["negocio_declarado"]["costo_observar_dia"])


def ficha(c, filas, respuesta, estado, recorrido=None):
    """La valoración cualitativa de sensibilidad se revisa con la respuesta original."""
    conclusion = respuesta["conclusion"]
    opcion = respuesta.get("opcion")
    if conclusion == "cambiar":
        i = 1 + c["opciones_ensayo"].index(opcion)
    elif conclusion in ("conviene_mantener","nada_compensa","falta_evidencia","sin_modelo"):
        if opcion is not None:
            raise ValueError("La conclusión no admite intervención")
        i = 0 if conclusion in ("conviene_mantener","nada_compensa") else conclusion
    else:
        raise ValueError("Conclusión desconocida")
    r = calificar(c,filas,i,respuesta.get("miran"))
    gasto = recursos(c, estado)
    neto = None
    if recorrido is not None:
        if type(i) is not int or len(recorrido)!=REPETICIONES:
            raise ValueError("Recorrido no comparable")
        if any(x["observacion"]!=gasto["observacion_mxn"] for x in recorrido):
            raise ValueError("Costo de observación inconsistente")
        neto = {k:mean(x[k]-base[k] for x,base in zip(recorrido,filas[0]))
                for k in ("margen28","margen")}
    return dict(conclusion=conclusion, eleccion=i, opcion=opcion, recursos=gasto,
                evidencia=respuesta.get("evidencia"), sensibilidad=respuesta.get("sensibilidad_miran"),
                cumplimiento_miran=r.pop("miran_desconocido"), resultado=r,
                margen_recorrido_vs_mantener_mxn=neto)


def informe(casos):
    """No omitir errores del adaptador. Representarlos en su estrategia como {'error': texto}."""
    if any(set(x)!=set(ESTRATEGIAS) for x in casos.values()):
        raise ValueError("Falta una estrategia")
    def difiere(x):
        return x["buffalo"].get("eleccion") != x["regla"].get("eleccion")
    totales = {}
    for nombre in ESTRATEGIAS:
        registros = [x[nombre] for x in casos.values()]
        resultados = [r["resultado"] for r in registros if "error" not in r]
        perdidas = [r["perdida_mxn"] for r in resultados if r["perdida_mxn"] is not None]
        totales[nombre] = dict(negocios=len(registros), errores=len(registros)-len(resultados),
            estados=dict(Counter(r["estado"] for r in resultados)),
            aceptables=sum(r["aceptable"] is True for r in resultados),
            coincide_media=sum(r.get("coincide_mejor_media",False) for r in resultados),
            con_perdida_estimable=len(perdidas), perdida_media_mxn=mean(perdidas) if perdidas else None)
    pares = [x for x in casos.values() if all(x[n].get("resultado",{}).get("perdida_mxn") is not None
                                             for n in ("buffalo","regla"))]
    return dict(totales=totales, comparables=len(pares),
                perdida_media_pareada_mxn={n:mean(x[n]["resultado"]["perdida_mxn"] for x in pares)
                                           if pares else None for n in ("buffalo","regla")},
                casos=[dict(id=k, discrepancia=difiere(casos[k]), estrategias=casos[k])
                       for k in sorted(casos,key=lambda k:not difiere(casos[k]))])
