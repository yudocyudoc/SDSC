"""Construye familias privadas de llegadas, compatibles con variantes de clientela.

python -m sdsc.generar_llegadas --semilla 1234 --salida /tmp/llegadas
"""
import argparse
import hashlib
import json
from pathlib import Path

from .generar_clientela import ZONAS
from .clientela import ESCENARIOS as CLIENTELA, variante as clientela
from .llegadas import ESCENARIOS, variante


def construir(base, escenarios, semilla, salida, perfiles=("historico",)):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    manifiesto = []
    for zona in ZONAS:
        c = json.loads((Path(base) / f"vivo-{zona}.json").read_text(encoding="utf-8"))
        # Misma derivación que generar_clientela para poder cruzar las familias.
        c["semilla"] = int.from_bytes(hashlib.sha256(f"{semilla}:{zona}".encode()).digest()[:4], "big")
        if "semillas" in c:
            c["semillas"] = {k: int.from_bytes(hashlib.sha256(f"{semilla}:{zona}:{k}".encode()).digest()[:4], "big")
                             for k in c["semillas"]}
        for perfil in perfiles:
            for e in escenarios:
                v = variante(clientela(c, perfil), e)
                v["id"] = f"llegadas-{zona}-{e.replace('_','-')}-{perfil.replace('_','-')}"
                archivo = salida / (v["id"] + ".json")
                contenido = json.dumps(v, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
                archivo.write_text(contenido, encoding="utf-8")
                manifiesto.append({"archivo": archivo.name, "zona": zona, "llegadas": e, "clientela": perfil,
                                   "sha256": hashlib.sha256(contenido.encode()).hexdigest()})
    (salida / "manifiesto.json").write_text(json.dumps({"semilla": semilla, "mundos": manifiesto}, indent=2) + "\n", encoding="utf-8")
    return manifiesto


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", default="casos")
    p.add_argument("--salida", required=True)
    p.add_argument("--semilla", required=True, type=int)
    p.add_argument("--escenarios", nargs="+", choices=ESCENARIOS, default=list(ESCENARIOS))
    p.add_argument("--clientela", nargs="+", choices=tuple(CLIENTELA), default=["historico"])
    a = p.parse_args()
    if a.semilla < 0:
        p.error("semilla debe ser no negativa")
    if len(set(a.escenarios)) != len(a.escenarios) or len(set(a.clientela)) != len(a.clientela):
        p.error("no repita perfiles")
    print(f"{len(construir(a.base, a.escenarios, a.semilla, a.salida, a.clientela))} configuraciones privadas generadas.")


if __name__ == "__main__":
    main()
