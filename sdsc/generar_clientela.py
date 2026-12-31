"""Genera configuraciones privadas reproducibles, no registros ni verdad por defecto.

python -m sdsc.generar_clientela --salida /tmp/clientela --semilla 1234
"""
import argparse
import hashlib
import json
from pathlib import Path

from .clientela import ESCENARIOS, variante

ZONAS = ("reforma", "roma", "del-valle", "hospital", "universitaria")

def construir(base, escenarios, semilla, salida):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    manifiesto = []
    for zona in ZONAS:
        c = json.loads((Path(base) / f"vivo-{zona}.json").read_text(encoding="utf-8"))
        # Semilla de identidad común dentro de la zona; no usar hash() de Python.
        c["semilla"] = int.from_bytes(hashlib.sha256(f"{semilla}:{zona}".encode()).digest()[:4], "big")
        # Las cinco plantillas vivo fijan semillas por capa. Se renuevan también
        # si existen para que la semilla de familia controle el mundo completo.
        if "semillas" in c:
            c["semillas"] = {k: int.from_bytes(hashlib.sha256(f"{semilla}:{zona}:{k}".encode()).digest()[:4], "big") for k in c["semillas"]}
        for e in escenarios:
            v = variante(c, e)
            v["id"] = f"clientela-{zona}-{e.replace('_','-')}"
            archivo = salida / (v["id"] + ".json")
            contenido = json.dumps(v, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            archivo.write_text(contenido, encoding="utf-8")
            manifiesto.append({"archivo": archivo.name, "zona": zona, "escenario": e,
                "sha256": hashlib.sha256(contenido.encode()).hexdigest()})
    (salida / "manifiesto.json").write_text(json.dumps({"semilla": semilla, "mundos": manifiesto}, indent=2) + "\n", encoding="utf-8")
    return manifiesto

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", default="casos")
    p.add_argument("--salida", required=True)
    p.add_argument("--semilla", required=True, type=int)
    p.add_argument("--escenarios", nargs="+", choices=tuple(ESCENARIOS), default=list(ESCENARIOS))
    a = p.parse_args()
    if a.semilla < 0:
        p.error("semilla debe ser no negativa")
    print(f"{len(construir(a.base, a.escenarios, a.semilla, a.salida))} configuraciones privadas generadas.")
if __name__ == "__main__":
    main()
