"""Contraste de balances de mesas con CSV observables, sin consultar el generador."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from math import exp
from pathlib import Path


def minutos(hora):
    h, m = hora.split(":")[:2]
    return int(h)*60 + int(m)


def evaluar(carpeta, corte="2027-04-05", tolerancia=1.5):
    """El corte y la tolerancia (MAE en mesas) se fijan antes de puntuar."""
    carpeta = Path(carpeta)
    if not all((carpeta/(k+".csv")).exists() for k in ("salon","canales","pos")):
        return dict(estado="suspendida", pedir="Registrar canal por ticket y mesas ocupadas cada 5 minutos")
    if not tolerancia > 0:
        raise ValueError("tolerancia positiva en mesas")
    with (carpeta/"canales.csv").open() as f:
        grupos = {x["ticket_id"]: int(x["grupo"]) for x in csv.DictReader(f) if x["canal"]=="salon"}
    entradas = Counter()
    with (carpeta/"pos.csv").open() as f:
        for x in csv.DictReader(f):
            grupo = grupos.pop(x["ticket_id"], None)
            if grupo:
                entradas[x["fecha"], minutos(x["hora"])//5, int(grupo>1)] += 1
    fotos = defaultdict(list)
    with (carpeta/"salon.csv").open() as f:
        for x in csv.DictReader(f):
            fotos[x["fecha"]].append((minutos(x["hora"])//5, int(x["ocupadas"]), int(x["mesas"])))
    if not any(k<corte for k in fotos) or not any(k>=corte for k in fotos):
        raise ValueError("se necesitan jornadas a ambos lados del corte")
    resultados = []
    # Dos stocks (mesas con solitarios y con grupos). La variante común
    # tiene la misma tasa de salida y equivale a un solo stock agregado.
    for solo, grupo in [(15,15),(30,30),(45,45),(60,60),(90,90),(30,60),(45,75),(60,90)]:
        retencion = [exp(-5/solo),exp(-5/grupo)]
        error, cuenta = [0.,0.], [0,0]
        for dia, serie in fotos.items():
            parte = int(dia >= corte)
            stock = [0.,0.]
            for instante, observado, capacidad in sorted(serie):
                error[parte] += abs(sum(stock)-observado)
                cuenta[parte] += 1
                for j in (0,1):
                    stock[j] = stock[j]*retencion[j] + entradas[dia,instante,j]
                if sum(stock)>capacidad:
                    escala = capacidad/sum(stock)
                    stock = [v*escala for v in stock]
        resultados.append(dict(minutos=[solo,grupo], ajuste=error[0]/cuenta[0], contraste=error[1]/cuenta[1]))
    candidatos = [x for x in resultados if x["ajuste"] <= tolerancia]
    vivos = [x["minutos"] for x in candidatos if x["contraste"] <= tolerancia]
    return dict(corte=corte, tolerancia=tolerancia, observaciones=cuenta, candidatos=resultados,
                compatibles=vivos, estado="revisar estructura o medición" if not vivos else "compatibilidad condicional",
                pedir="Cronometrar llegada, reserva y salida por tamaño de grupo en horas pico y valle")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("carpeta")
    p.add_argument("--corte", default="2027-04-05")
    p.add_argument("--tolerancia", type=float, default=1.5)
    print(json.dumps(evaluar(**vars(p.parse_args())),indent=2,ensure_ascii=False))
