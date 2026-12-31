"""Configuraciones privadas que cruzan surtido y familias anteriores."""
import argparse
import hashlib
import json
from pathlib import Path

from .generar_clientela import ZONAS
from .clientela import ESCENARIOS as CLIENTELA, variante as clientela
from .llegadas import ESCENARIOS as LLEGADAS, variante as llegadas
from .servicio import ESCENARIOS as SERVICIO, variante as servicio
from .deterioro import ESCENARIOS as DETERIORO, variante as deterioro
from .abasto import ESCENARIOS as ABASTO, variante as abasto
from .surtido import ESCENARIOS, variante


def construir(base, escenarios, semilla, salida, perfiles=("historico",),
              llegadas_perfiles=("historico",), servicio_perfiles=("historico",), deterioro_perfiles=("historico",), abasto_perfiles=("caducidad_larga",)):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    manifiesto = []
    for zona in ZONAS:
        c = json.loads((Path(base)/f"vivo-{zona}.json").read_text(encoding="utf-8"))
        c["semilla"] = int.from_bytes(hashlib.sha256(f"{semilla}:{zona}".encode()).digest()[:4], "big")
        if "semillas" in c:
            c["semillas"] = {k:int.from_bytes(hashlib.sha256(f"{semilla}:{zona}:{k}".encode()).digest()[:4],"big")
                             for k in c["semillas"]}
        for pc in perfiles:
            for pl in llegadas_perfiles:
                for ps in servicio_perfiles:
                    for pd in deterioro_perfiles:
                        for pa in abasto_perfiles:
                            for e in escenarios:
                                v = variante(abasto(deterioro(servicio(llegadas(clientela(c,pc),pl),ps),pd),pa),e)
                                v["id"] = f"surtido-{zona}-{e}-{pa}-{pd}-{ps}-{pl}-{pc}".replace("_","-")
                                v["traza_servicio"] = True
                                archivo = salida/(v["id"]+".json")
                                contenido = json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+"\n"
                                archivo.write_text(contenido,encoding="utf-8")
                                manifiesto.append(dict(archivo=archivo.name,zona=zona,surtido=e,abasto=pa,deterioro=pd,servicio=ps,
                                    llegadas=pl,clientela=pc,sha256=hashlib.sha256(contenido.encode()).hexdigest()))
    (salida/"manifiesto.json").write_text(json.dumps(dict(semilla=semilla,mundos=manifiesto),indent=2)+"\n",encoding="utf-8")
    return manifiesto


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",default="casos")
    p.add_argument("--salida",required=True)
    p.add_argument("--semilla",required=True,type=int)
    p.add_argument("--escenarios",nargs="+",choices=ESCENARIOS,default=list(ESCENARIOS))
    p.add_argument("--clientela",nargs="+",choices=tuple(CLIENTELA),default=["historico"])
    p.add_argument("--llegadas",nargs="+",choices=LLEGADAS,default=["historico"])
    p.add_argument("--servicio",nargs="+",choices=SERVICIO,default=["historico"])
    p.add_argument("--deterioro",nargs="+",choices=DETERIORO,default=["historico"])
    p.add_argument("--abasto",nargs="+",choices=ABASTO,default=["caducidad_larga"])
    a=p.parse_args()
    if a.semilla<0 or any(len(v)!=len(set(v)) for v in (a.escenarios,a.clientela,a.llegadas,a.servicio,a.deterioro,a.abasto)):
        p.error("semilla no negativa y perfiles sin duplicados")
    print(f"{len(construir(a.base,a.escenarios,a.semilla,a.salida,a.clientela,a.llegadas,a.servicio,a.deterioro,a.abasto))} configuraciones privadas generadas.")


if __name__=="__main__":
    main()
