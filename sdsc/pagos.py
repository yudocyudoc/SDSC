"""Cobros y conciliación. Importes internos en centavos de MXN."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

TARJETAS = ("debito", "credito")
COLUMNAS = {
    "terminal": "fecha hora ticket_id parte medio evento importe propina comision",
    "cobros": "fecha hora ticket_id parte medio evento importe propina",
    "cortes": "fecha fondo esperado contado diferencia",
    "banco": "fecha origen medio importe",
}
UNIDADES = {
    "terminal": "Intento de tarjeta en MXN. Sólo cobro y devolución mueven dinero. Comisión separada.",
    "cobros": "Movimientos registrados por folio y parte, MXN con signo. Propina separada.",
    "cortes": "Arqueo diario en MXN. Esperado y contado incluyen fondo y excluyen propinas retiradas.",
    "banco": "Depósito neto en MXN por medio y día de origen. Fecha es el abono.",
}
TASAS = ("tarjeta", "credito", "dividir", "rechazo", "rescate", "cancelar",
         "devolver", "propina", "tasa_propina", "tasa_debito", "tasa_credito", "error_caja")


def validar(p):
    for k in TASAS:
        if type(p[k]) not in (int, float) or not 0 <= p[k] <= 1:
            raise ValueError(k)
    for k in ("fondo", "descuadre", "dias_debito", "dias_credito", "dias_app"):
        if type(p[k]) is not int or not 0 <= p[k] <= (30 if k.startswith("dias") else 100000):
            raise ValueError(k)
    if type(p["sin_red"]) is not bool:
        raise ValueError("sin_red")


def tasa(monto, factor):
    return int((monto*Decimal(str(factor))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def abono(fecha, dias):
    f = date.fromisoformat(fecha)
    while dias:
        f += timedelta(days=1)
        if f.weekday() < 5:
            dias -= 1
    return f.isoformat()


def intentar(p, rng, visita, hora, total, afinidad):
    """Reserva atómica. Si falla una parte se anulan autorizaciones previas."""
    app = visita["canal"] == "delivery"
    filas = []

    def anotar(parte, medio, evento, importe, propina=0, comision=0):
        filas.append(dict(fecha=visita["dia"], segundo=hora, ticket_id="", parte=parte,
                          medio=medio, evento=evento, importe=importe, propina=propina,
                          comision=comision))

    if app:
        anotar(1, "app", "cobro", total)
        return filas, "app"
    if rng.random() < p["cancelar"]:
        return filas, None
    n = visita["grupo"] if visita["grupo"] > 1 and rng.random() < p["dividir"] else 1
    cuota, resto = divmod(total, n)
    for j in range(1, n+1):
        monto = cuota + int(j <= resto)
        preferencia = afinidad if j == 1 else rng.random()
        ajuste = .6*(preferencia-.5) + min(.20, (monto-9000)/50000) + .05*(hora < 36000)
        prob = p["tarjeta"]
        if 0 < prob < 1:
            prob = min(1., max(0., prob+ajuste))
        medio = "efectivo"
        if rng.random() < prob:
            medio = "credito" if rng.random() < p["credito"] else "debito"
            if p["sin_red"] or rng.random() < p["rechazo"]:
                anotar(j, medio, "sin_red" if p["sin_red"] else "rechazo", monto)
                if rng.random() >= p["rescate"]:
                    for x in filas:
                        if x["evento"] == "cobro":
                            x.update(evento="anulado", comision=0, propina=0)
                    return filas, None
                medio = "efectivo"
        extra = tasa(monto,p["tasa_propina"]) if rng.random() < p["propina"] else 0
        cargo = tasa(monto+extra,p["tasa_"+medio]) if medio in TARJETAS else 0
        anotar(j, medio, "cobro", monto, extra, cargo)
    medios = {x["medio"] for x in filas if x["evento"]=="cobro"}
    return filas, next(iter(medios)) if len(medios)==1 else "mixto"


def cerrar(p, rng, g, filas, visitas):
    # Devolución completa al entregar. Se conserva el consumo y la comisión original.
    entregas = {v["ticket"]:v["entrega"] for v in visitas if v["ticket"] and
                v["canal"]!="delivery" and rng.random() < p["devolver"]}
    filas.extend([dict(x, evento="devolucion", segundo=entregas[x["ticket_id"]],
                       importe=-x["importe"], propina=-x["propina"], comision=0)
                  for x in filas if x["evento"]=="cobro" and x["ticket_id"] in entregas])
    filas.sort(key=lambda x:x["segundo"])
    comision = sum(x["comision"] for x in filas)
    dev = -sum(x["importe"] for x in filas if x["evento"]=="devolucion")
    propinas = sum(x["propina"] for x in filas)
    error = int(rng.choice([-1,1]))*p["descuadre"] if rng.random()<p["error_caja"] else 0
    g.update(terminal=comision/100, devoluciones=dev/100, propinas=propinas/100,
             ventas_netas=round(g["ventas"]-dev/100,2), ajuste_caja=error,
             variable=round(g["insumos"]+g["merma"]+comision/100,2))
    g["margen"] = round(g["ventas_netas"]+error-g["variable"]-g["nomina"]-g["fijo"]-g["gastos_app"],2)


def observar(cfg, R, T, perdidos, hora):
    p = cfg["pagos"]
    T.update({k:[] for k in COLUMNAS})
    banco, contado, esperado = defaultdict(int), defaultdict(int), defaultdict(int)
    for x in R["movimientos"]:
        f, medio, tk = x["fecha"], x["medio"], x["ticket_id"]
        fila = dict(fecha=f, hora=hora(x["segundo"],True), ticket_id=tk, parte=x["parte"],
                    medio=medio, evento=x["evento"], importe=x["importe"]/100, propina=x["propina"]/100)
        if medio in TARJETAS:
            T["terminal"].append(dict(fila, comision=x["comision"]/100))
        if x["evento"] not in ("cobro","devolucion"):
            continue
        if not perdidos[tk]:
            T["cobros"].append(fila)
        if medio=="efectivo":
            contado[f] += x["importe"]
            if not perdidos[tk]:
                esperado[f] += x["importe"]
        elif medio in TARJETAS:
            banco[f,medio] += x["importe"]+x["propina"]-x["comision"]
    for g in R["gestion"]:
        f = g["fecha"]
        if g["ventas_app"]:
            # El empaque es gasto del local, no una retención de la plataforma.
            banco[f,"app"] = g["abono_app_centavos"]
        fisico = contado[f]+100*(p["fondo"]+g["ajuste_caja"])
        libro = esperado[f]+100*p["fondo"]
        T["cortes"].append(dict(fecha=f, fondo=p["fondo"], esperado=libro/100,
                                contado=fisico/100, diferencia=(fisico-libro)/100))
    for (origen,medio), valor in banco.items():
        fecha = abono(origen,p["dias_"+medio])
        if fecha <= cfg["fin"]:
            T["banco"].append(dict(fecha=fecha, origen=origen, medio=medio, importe=valor/100))
    T["banco"].sort(key=lambda x:(x["fecha"],x["origen"],x["medio"]))
