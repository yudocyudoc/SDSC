"""python -m sdsc.contraste_barrio > docs/barrio.json"""
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
import json
import numpy as np
from .registros import generar


def evaluar(T, R):
    dias = len(R["dias"])
    v = [x for x in R["visitas"] if x["canal"]!="delivery"]
    r = Counter(x["resultado"] for x in v)
    n = len(v)
    s = R["salon"]
    t = len(set(x[1] for x in R["lineas"]))
    caja = {x["ticket_id"] for x in T["pos"]}
    pagados = [x for x in v if x["ticket"]]
    w = [x["espera_min"] for x in v if x["ticket"]]
    muestra = T["muestra"]
    g = {k:sum(x[k] for x in R["gestion"])*30/dias for k in
         ("ventas","ventas_app","nomina","insumos","merma","terminal","gastos_app","fijo","margen")}
    def kg(idx):
        return sum(x[idx] for x in R["inventario"] if x[1]=="cafe_g")*.03/dias
    def espera(canal):
        return mean(x["espera_min"] for x in v if x["ticket"] and x["canal"]==canal)
    return {k:round(float(a),3) for k,a in dict(
        pasos_dia=sum(x["personas"] for x in R["calle"])/dias,
        personas_dia=sum(x["grupo"] for x in v)/dias, grupos_dia=n/dias,
        compras_local_dia=r["compro"]/dias, pedidos_app_dia=len(R["envios"])/dias,
        tickets_dia=t/dias, tickets_pos_dia=len(caja)/dias, ticket_mxn=g["ventas"]*dias/30/t,
        conversion_grupos_pct=100*r["compro"]/n,
        conversion_muestra_pct=100*mean(x["pago_observado"] for x in muestra),
        registrados_por_100_entradas=100*len(caja)/sum(x["entradas"] for x in T["sensor"]),
        sin_mesa_pct=100*r["sin_mesa"]/n, desistimiento_pct=100*r["no_se_formo"]/n,
        abandono_pct=100*r["abandono"]/(n-r["sin_mesa"]-r["no_se_formo"]),
        cola_seg=mean(x["atiende"]-x["llega"] for x in pagados),
        caja_seg=mean(x["paga"]-x["atiende"] for x in pagados),
        preparacion_seg=mean(x["entrega"]-x["paga"] for x in pagados),
        espera_salon_min=espera("salon"), espera_llevar_min=espera("llevar"),
        espera_p90_min=np.percentile(w,90), mesas_pct=100*mean(x["ocupadas"]/x["mesas"] for x in s),
        plazas_pct=100*mean(x["sentados"]/x["plazas"] for x in s),
        cafe_kg_consumo_mes=kg(4), cafe_kg_merma_mes=kg(5),
        margen_pct=100*g["margen"]/g["ventas"], **g).items()}


CAMBIOS = {
    "base":None, "app":dict(tipo="local",delivery=.2),
    "menos_paso":dict(tipo="calle",paso=.24),
    "menor_captacion":dict(tipo="calle",captacion=2.25),
    "caja_lenta":dict(tipo="local",demora_caja=2.5)
}


def escenario(nombre, semilla=20270104):
    cambio = CAMBIOS[nombre]
    c = json.loads(Path("casos/barrio-01.json").read_text(encoding="utf-8"))
    c["semilla"] = semilla
    c["id"] = "barrio-" + nombre
    if cambio:
        inicio = date.fromisoformat(c["inicio"])
        dias = (date.fromisoformat(c["fin"])-inicio).days+1
        c["cambios"].append(dict(cambio,desde=(inicio+timedelta(days=dias//2)).isoformat()))
    return c


def correr(prueba):
    nombre, semilla = prueba
    c = escenario(nombre, semilla)
    T, R = generar(c)
    corte = R["dias"][len(R["dias"])//2]["fecha"]

    def tramo(posterior):
        def dentro(f):
            return (f >= corte) == posterior
        t = {k:[x for x in T[k] if dentro(x["fecha"])] for k in ("pos","muestra","sensor")}
        r = {}
        for k in ("dias","visitas","salon","lineas","gestion","inventario","calle","envios"):
            def fecha(x):
                if isinstance(x, tuple):
                    return x[0]
                return x["dia" if k=="visitas" else "fecha"]
            r[k] = [x for x in R[k] if dentro(fecha(x))]
        datos = evaluar(t,r)
        datos["venta_pos_dia"] = round(sum(x["cantidad"]*x["precio_unitario"] for x in t["pos"])/len(r["dias"]),2)
        return datos

    return dict(escenario=nombre, semilla=semilla, corte=corte,
                antes=tramo(False), despues=tramo(True))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    pruebas = [(k,s) for k in CAMBIOS for s in [20270104,20270105,20270106]]
    with ProcessPoolExecutor(3) as pool:
        print(json.dumps(list(pool.map(correr,pruebas)),indent=2,allow_nan=False))
