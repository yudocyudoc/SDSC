"""Convierte lo que pasó en lo que una cafetería digitalizada habría registrado, con sus errores normales."""
from datetime import date

from .mecanismos import semilla_dia
from .mundo import INSUMOS, azar, simular, vigentes

TABLAS = {
    "pos": ["ticket_id", "fecha", "hora", "articulo", "cantidad", "precio_unitario", "pago", "socio_id", "cajero_id"],
    "comandas": ["comanda_id", "ticket_id", "fecha", "hora_emision", "hora_cierre", "articulo", "barista_id"],
    "sensor": ["fecha", "hora", "entradas", "personas_en_fila"],
    "inventario": ["fecha", "insumo", "tipo", "cantidad", "unidad"],
    "turnos": ["fecha", "persona_id", "puesto", "entrada", "salida"],
    "precios": ["fecha", "articulo", "precio"],
    "resenas": ["fecha", "estrellas"],
    "contexto": ["fecha", "dia_semana", "festivo", "lluvia_mm", "temp_max"],
}
EXTRAS = {
    "salon": ["fecha", "hora", "mesas", "plazas", "ocupadas", "sentados", "limpieza"],
    "canales": ["fecha", "ticket_id", "canal", "grupo"],
    "envios": ["fecha", "ticket_id", "solicitud", "listo", "recibido"],
    "costos": ["fecha", "gastos_app", "nomina", "variable", "fijo", "refuerzo"],
    "conteo": ["fecha", "hora", "no_se_formo", "abandono", "sin_mesa"],
    "muestra_surtido": ["fecha","hora","primer_articulo","agotados","pedidas","faltantes","ofertas","sustituidas","omitidas","pago_observado"],
    "pedidos_insumos": ["fecha", "insumo", "cantidad", "cantidad_confirmada", "unidad", "fecha_prevista"],
}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
CONFUSION = {"latte": "capuchino", "capuchino": "latte", "americano": "espresso", "latte_avena": "latte", "concha": "croissant"}


def hhmm(s, seg=False):
    s = int(s)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}" + (f":{s % 60:02d}" if seg else "")


def registrar(cfg, R):
    T = {k: [] for k in TABLAS}
    d0 = date.fromisoformat(cfg["inicio"])
    G = {}

    def r(f, uso):  # azar de los registros, separado del azar del mundo
        if (f, uso) not in G:
            G[f, uso] = azar(semilla_dia(cfg, date.fromisoformat(f)), (date.fromisoformat(f) - d0).days, 100 + uso)
        return G[f, uso]

    precios = {d["fecha"]: d["precio"] for d in R["dias"]}
    perdidos = {}
    grupos = {}
    for f, tk, tt, art, precio, pago, socio, caj in R["lineas"]:
        if tk not in perdidos:
            falla = vigentes(cfg, date.fromisoformat(f), "registro")
            perdidos[tk] = r(f, 0).random() < (falla[0]["fraccion_perdida"] if falla else .002)
        if perdidos[tk]:
            continue
        if r(f, 1).random() < .012:
            art = CONFUSION.get(art, art)
            # En el perfil financiero el error afecta al registro, no al cobro ya autorizado.
            if "pagos" not in cfg:
                precio = precios[f][art]
        pasa_tarjeta = socio is not None
        k = (tk, art, precio)
        if k in grupos:
            grupos[k]["cantidad"] += 1
            continue
        grupos[k] = dict(ticket_id=tk, fecha=f, hora=hhmm(tt), articulo=art, cantidad=1, precio_unitario=precio,
                         pago=pago, socio_id=f"S{(socio * 7919) % 99991:05d}" if pasa_tarjeta else "", cajero_id=caj)
        T["pos"].append(grupos[k])

    # la pantalla de comandas se cierra cuando el barista se acuerda: a veces varias juntas, a veces nunca
    espera = {}
    for b in sorted(R["bebidas"], key=lambda b: (b["dia"], b["lista"], b["ticket"])):
        f, g = b["dia"], r(b["dia"], 2)
        fila = dict(comanda_id="", ticket_id=b["ticket"], fecha=f, hora_emision=hhmm(b["emite"], True),
                    hora_cierre="", articulo=b["articulo"], barista_id=b["barista"])
        T["comandas"].append(fila)
        if g.random() < .03:
            continue
        pend = espera.setdefault((f, b["barista"]), [])
        pend.append(fila)
        if g.random() < .6:
            for x in pend:
                x["hora_cierre"] = hhmm(b["lista"], True)
            pend.clear()
    # el folio se asigna al emitir: no debe delatar en qué orden se terminaron las bebidas
    T["comandas"].sort(key=lambda x: (x["fecha"], x["hora_emision"], x["ticket_id"], x["articulo"], x["hora_cierre"]))
    for i, x in enumerate(T["comandas"], 1):
        x["comanda_id"] = f"C{i:06d}"

    entran = {}
    for v in R["visitas"]:
        if v.get("canal") == "delivery":
            continue
        k = (v["dia"], int(v["llega"]) // 300 * 300)
        g = r(v["dia"], 3)
        x = g.random()
        entran[k] = entran.get(k, 0) + v.get("grupo", 1) * (0 if x < .04 else 2 if x > .985 else 1)
    for f, m, n, _ in R["fila"]:
        g = r(f, 4)
        T["sensor"].append(dict(fecha=f, hora=hhmm(m), entradas=entran.get((f, m), 0),
                                personas_en_fila=max(0, n + int(g.choice([-1, 0, 1], p=[.05, .9, .05])))))

    for f, k, _, entra, _, merma, final in R["inventario"]:
        g = r(f, 5)
        nom, uni = k.rsplit("_", 1) if "_" in k else (k, "pza")
        div, paso, u = {"g": (1000, .1, "kg"), "ml": (1000, .5, "L")}.get(uni, (1, 1 if k != "vasos" else 10, "pza"))
        red = lambda q: round(round(q / div / paso) * paso, 1)
        if entra:
            T["inventario"].append(dict(fecha=f, insumo=nom, tipo="compra", cantidad=round(entra / div, 2), unidad=u))
        if k not in INSUMOS and merma >= 1 and g.random() < .85:
            T["inventario"].append(dict(fecha=f, insumo=nom, tipo="merma", cantidad=round(merma), unidad=u))
        if k in INSUMOS and g.random() > .05:
            T["inventario"].append(dict(fecha=f, insumo=nom, tipo="conteo", cantidad=max(0, red(final * g.normal(1, .012))), unidad=u))

    for f, p, puesto, a, b in R["turnos"]:
        T["turnos"].append(dict(fecha=f, persona_id=p, puesto=puesto, entrada=hhmm(a), salida=hhmm(b)))
    previo = {}
    for d in R["dias"]:
        f = d["fecha"]
        for a, p in d["precio"].items():
            if previo.get(a) != p:
                T["precios"].append(dict(fecha=f, articulo=a, precio=p))
        previo = d["precio"]
        T["contexto"].append(dict(fecha=f, dia_semana=DIAS[date.fromisoformat(f).weekday()], festivo=int(d["festivo"]),
                                  lluvia_mm=d["lluvia_mm"], temp_max=d["temp_max"]))
    for v in R["visitas"]:
        g = r(v["dia"], 6)
        x, y = g.random(), g.normal(0, .7)
        if x < (.012 if v["resultado"] == "compro" else .05):
            base = 5.1 - .22 * v["espera_min"] - (1.5 if v["resultado"] != "compro" else 0)
            T["resenas"].append(dict(fecha=v["dia"], estrellas=int(min(5, max(1, round(base + y))))))
    if "salon" in R:
        T.update({k: [] for k in EXTRAS if k not in ("pedidos_insumos","muestra_surtido")})
        cuentas = {}
        for v in R["visitas"]:
            if v["ticket"] and not perdidos[v["ticket"]]:
                T["canales"].append(dict(fecha=v["dia"], ticket_id=v["ticket"], canal=v["canal"], grupo=v["grupo"]))
            if v["resultado"] in ("sin_mesa", "no_se_formo", "abandono"):
                clave = (v["dia"], int(v["llega"])//900*900)
                cuentas.setdefault(clave, dict(no_se_formo=0, abandono=0, sin_mesa=0))[v["resultado"]] += 1
        for x in R["salon"]:
            f, t = x["fecha"], x["segundo"]
            T["salon"].append(dict(hora=hhmm(t), **{k:x[k] for k in EXTRAS["salon"] if k != "hora"}))
            if t % 900 == 0:
                T["conteo"].append(dict(fecha=f, hora=hhmm(t), **cuentas.get((f,t),dict(no_se_formo=0, abandono=0, sin_mesa=0))))
        for f, tk, a, b, c in R["envios"]:
            T["envios"].append(dict(fecha=f, ticket_id=tk, solicitud=hhmm(a,True),
                                    listo=hhmm(b,True), recibido=hhmm(c,True)))
        T["costos"] = [{k:x[k] for k in EXTRAS["costos"]} for x in R["gestion"]]
    if "barrio" in cfg:
        from .barrio import observar
        observar(cfg["barrio"], R, T, r, hhmm)
    if "pagos" in cfg:
        from .pagos import observar
        observar(cfg, R, T, perdidos, hhmm)
    if "pedidos_insumos" in R:
        T["pedidos_insumos"] = []
        for x in R["pedidos_insumos"]:
            k = x["insumo"]
            nom, uni = k.rsplit("_",1) if "_" in k else (k,"pza")
            div,u = {"g":(1000,"kg"),"ml":(1000,"L")}.get(uni,(1,"pza"))
            T["pedidos_insumos"].append(dict(fecha=x["fecha"],insumo=nom,
                cantidad=x["cantidad"]/div,cantidad_confirmada=x["cantidad_confirmada"]/div,
                unidad=u,fecha_prevista=x["fecha_prevista"]))
    return T


def generar(cfg):
    R = simular(cfg)
    return registrar(cfg, R), R
