"""Ensayo de adquisición de evidencia. Solo lee registros públicos de datos/."""
import argparse
import csv
import json
from pathlib import Path

from .registros import TABLAS, EXTRAS

# Unidades de esfuerzo y días de disponibilidad. Supuestos del experimento.
TARIFAS = {k: (1, 0) for k in TABLAS | EXTRAS}
TARIFAS.update(pos=(0, 0), salon=(4, 2), conteo=(8, 5), costos=(2, 1), envios=(2, 1))
POLITICAS = ("completa", "progresiva", "barata", "discriminante", "decision", "parada")


class Expediente:
    def __init__(self, carpeta, presupuesto, desde, hasta):
        self.carpeta = Path(carpeta)
        self.saldo = presupuesto
        self.desde, self.hasta = desde, hasta
        self.bitacora = []
        self.dias = 0

    def pedir(self, tabla):
        costo, dias = TARIFAS[tabla]
        if costo > self.saldo:
            raise ValueError("presupuesto agotado")
        with (self.carpeta / (tabla + ".csv")).open(encoding="utf8") as archivo:
            filas = [x for x in csv.DictReader(archivo) if self.desde <= x["fecha"] <= self.hasta]
        self.saldo -= costo
        self.dias += dias
        self.bitacora.append(dict(tabla=tabla, filas=len(filas), costo=costo, demora=dias))
        return filas


def investigar(carpeta, politica, presupuesto=40, desde="", hasta="9999"):
    """Pregunta acotada: ¿se perdieron grupos por falta de mesa, fila o ambas?"""
    if politica not in POLITICAS or desde > hasta or presupuesto < 0:
        raise ValueError("política, fechas o presupuesto inválidos")
    e = Expediente(carpeta, presupuesto, desde, hasta)
    pendientes = [k for k in TARIFAS if (Path(carpeta)/(k+".csv")).is_file()]
    if "pos" not in pendientes:
        raise ValueError("falta POS")
    # Los cuatro mundos son combinaciones de pérdidas, no causas de la caída de ventas.
    mundos = ["ninguna", "mesa", "fila", "ambas"]
    sin_avance = 0
    hallazgos = {}
    estado = "suspendida"
    while pendientes:
        if not e.bitacora:
            k = "pos"
        elif politica == "barata":
            k = min(pendientes, key=lambda x: TARIFAS[x])
        elif politica in ("discriminante", "parada", "decision"):
            # Contraste directo conocido de antemano. La política de decisión
            # primero solicita costos para contextualizar el posible cambio.
            k = "costos" if politica == "decision" and "costos" in pendientes else "conteo"
            if k not in pendientes:
                break
        else:
            k = pendientes[0]
        if TARIFAS[k][0] > e.saldo:
            break
        pendientes.remove(k)
        filas = e.pedir(k)
        antes = len(mundos)
        if k == "pos":
            hallazgos["tickets"] = len({x["ticket_id"] for x in filas})
            hallazgos["venta_pos"] = sum(int(x["cantidad"])*float(x["precio_unitario"]) for x in filas)
        if k == "costos":
            hallazgos["gasto_app"] = round(sum(float(x["gastos_app"]) for x in filas),2)
        if k == "salon" and filas:
            hallazgos["fotos_sin_mesa_libre"] = sum(int(x["mesas"]) == int(x["ocupadas"])+int(x["limpieza"]) for x in filas)
        if k == "conteo" and filas:
            # Sólo los eventos positivos descartan. No asumir cobertura completa.
            for campo in ("sin_mesa", "no_se_formo", "abandono"):
                hallazgos[campo] = sum(int(x[campo]) for x in filas)
            if hallazgos["sin_mesa"]:
                mundos = [m for m in mundos if m in ("mesa", "ambas")]
            if hallazgos["abandono"] + hallazgos["no_se_formo"]:
                mundos = [m for m in mundos if m in ("fila", "ambas")]
        e.bitacora[-1]["compatibles"] = mundos.copy()
        sin_avance = sin_avance+1 if antes == len(mundos) else 0
        if len(mundos) == 1:
            estado = "resuelta"
            if politica != "completa":
                break
        if politica == "parada" and sin_avance >= 2:
            break
    return dict(politica=politica, estado=estado, compatibles=mundos,
                esfuerzo=presupuesto-e.saldo, dias=e.dias, observaciones=hallazgos,
                seguimiento=None if estado=="resuelta" else
                "Contar por intervalos de 15 min grupos sin mesa, que no se forman y que abandonan. Reabrir con cobertura documentada.",
                bitacora=e.bitacora)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("carpeta", type=Path)
    a.add_argument("--presupuesto", type=int, default=40)
    a.add_argument("--desde", default="")
    a.add_argument("--hasta", default="9999")
    args = a.parse_args()
    print(json.dumps([investigar(args.carpeta, p, args.presupuesto, args.desde, args.hasta)
                      for p in POLITICAS], ensure_ascii=False, indent=2))
