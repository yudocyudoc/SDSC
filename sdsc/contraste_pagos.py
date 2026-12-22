"""Comparación pública de incidentes de cobro durante cuatro semanas."""
from collections import Counter
from pathlib import Path
import json
from .registros import generar

INICIO, FIN = "2027-04-05", "2027-05-02"
CAMBIOS = {
    "base": {},
    "pos_incompleto": dict(tipo="registro", fraccion_perdida=.15),
    "sin_red": dict(tipo="pagos", sin_red=True),
    "descuadres": dict(tipo="pagos", error_caja=.6),
    "delivery": dict(tipo="local", delivery=.2),
}


def escenario(nombre):
    c = json.loads(Path("casos/barrio-pagos.json").read_text(encoding="utf-8"))
    c["id"] += "-" + nombre
    if CAMBIOS[nombre]:
        c["cambios"].append(dict(CAMBIOS[nombre],desde=INICIO,hasta=FIN))
    return c


def resumir(T, R, inicio, fin):
    def periodo(x):
        return inicio <= x["fecha"] <= fin
    pos = {x["ticket_id"] for x in T["pos"] if periodo(x)}
    terminal = [x for x in T["terminal"] if periodo(x)]
    partes = [x for x in R["movimientos"] if periodo(x) and x["evento"]=="cobro"]
    tickets = Counter(x["ticket_id"] for x in partes)
    reales = [x for x in R["gestion"] if periodo(x)]
    return dict(
        observaciones=dict(
            tickets_pos=len(pos),
            intentos_fallidos=sum(x["evento"] in ("rechazo","sin_red") for x in terminal),
            folios_tarjeta_sin_pos=len({x["ticket_id"] for x in terminal if x["evento"]=="cobro"}-pos),
            cortes_con_diferencia=sum(x["diferencia"]!=0 for x in T["cortes"] if periodo(x)),
            bancos_mxn=round(sum(x["importe"] for x in T["banco"] if periodo(x)),2)),
        evaluador=dict(
            compras=len(tickets), divididas=sum(n>1 for n in tickets.values()),
            canceladas=sum(v["resultado"]=="cancelado" for v in R["visitas"] if inicio<=v["dia"]<=fin),
            cobros_por_medio=dict(Counter(x["medio"] for x in partes)),
            **{k:round(sum(g[k] for g in reales),2) for k in
               ("ventas","devoluciones","ventas_netas","terminal","propinas","ajuste_caja","margen")}))


def correr(nombre):
    c = escenario(nombre)
    t,r = generar(c)
    return nombre, dict(periodo=resumir(t,r,INICIO,FIN), total=resumir(t,r,c["inicio"],c["fin"]))


if __name__=="__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:
        print(json.dumps(dict(pool.map(correr,CAMBIOS)), indent=2))
