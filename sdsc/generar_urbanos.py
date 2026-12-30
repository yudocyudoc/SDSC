"""Cinco historias completas. Escribe datos y verdad por separado, con resumen privado."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

from .generar import escribir
from .urbano import PERFILES

RAIZ=Path(__file__).resolve().parents[1]


def fichas(raiz):
    out={}
    for zona in PERFILES:
        clave=f"urbano-{zona}"
        d,v=raiz/"datos"/clave,raiz/"verdad"/clave
        with gzip.open(v/"visitas.csv.gz","rt",encoding="utf-8") as f:
            visitas=list(csv.DictReader(f))
        with (v/"gestion.csv").open(encoding="utf-8") as f:
            g=list(csv.DictReader(f))
        with (v/"inventario_real.csv").open(encoding="utf-8") as f:
            inv=list(csv.DictReader(f))
        with (d/"contexto.csv").open(encoding="utf-8") as f:
            contexto=list(csv.DictReader(f))
        assert len(g)==len(contexto)==366
        assert len({(x["dia"],x["persona"]) for x in visitas})==len(visitas)
        assert all(x["resultado"] and x["espera_min"] for x in visitas)
        assert max(abs(float(x["inicial"])+float(x["entra"])-float(x["consumo"])-float(x["merma"])-float(x["final"])) for x in inv)<.003
        c=Counter(x["resultado"] for x in visitas)
        w=sorted(float(x["espera_min"]) for x in visitas if x["resultado"]=="compro")
        out[clave]=dict(dias=len(g),resultados=dict(c),
            compras_dia=round(c["compro"]/len(g),2),
            espera_p90_min=round(w[int(.9*(len(w)-1))],2) if w else None,
            ventas_mxn=round(sum(float(x["ventas"]) for x in g),2),
            margen_operativo_mxn=round(sum(float(x["margen"]) for x in g),2),
            datos_sha256={x.name:sha256(x.read_bytes()).hexdigest() for x in sorted(d.iterdir()) if x.is_file()},
            verdad_sha256={x.name:sha256(x.read_bytes()).hexdigest() for x in sorted(v.iterdir()) if x.is_file()})
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--raiz",type=Path,default=RAIZ)
    p.add_argument("--solo-resumen",action="store_true")
    args=p.parse_args()
    if not args.solo_resumen:
        for z in PERFILES:
            c=json.loads((RAIZ/"casos"/f"urbano-{z}.json").read_text(encoding="utf-8"))
            print(c["id"],escribir(c,args.raiz),flush=True)
    r=fichas(args.raiz)
    ruta=args.raiz/"verdad"/"urbano-resumen.json"
    ruta.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Resumen del evaluador:",ruta)


if __name__=="__main__":
    main()
