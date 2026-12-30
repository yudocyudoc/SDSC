"""Materializa las cinco cafeterías enriquecidas sin publicar la clave."""
import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .generar import escribir
from .urbano import PERFILES
from .operacion import TAREAS

RAIZ=Path(__file__).resolve().parents[1]

def generar(zona,raiz):
    c=json.loads((RAIZ/"casos"/f"rico-{zona}.json").read_text(encoding="utf-8"))
    escribir(c,raiz)
    v=raiz/"verdad"/c["id"]
    def leer(nombre):
        with (v/nombre).open(encoding="utf-8") as f: return list(csv.DictReader(f))
    op=leer("operacion.csv")
    g=leer("gestion.csv")
    inv=leer("inventario_real.csv")
    with gzip.open(v/"visitas.csv.gz","rt",encoding="utf-8") as f: visitas=list(csv.DictReader(f))
    assert len(op)==len(g)==366
    assert len({(x["dia"],x["persona"]) for x in visitas})==len(visitas)
    assert all(x["resultado"] and x["espera_min"] for x in visitas)
    assert max(abs(float(x["inicial"])+float(x["entra"])-float(x["consumo"])-float(x["merma"])-float(x["final"])) for x in inv)<.003
    for x in op:
        assert int(x["tazas_preparadas"])==int(x["tazas_vendidas"])+int(x["tazas_merma"])
        for k in TAREAS:
            assert abs(sum(float(x[k+"_"+a+"_s"])*s for a,s in (("inicio",1),("entrada",1),("hecha",-1),("pendiente",-1))))<1e-5
    w=sorted(float(x["espera_min"]) for x in visitas if x["resultado"]=="compro")
    conteo=Counter(x["resultado"] for x in visitas)
    out=dict(dias=len(g),resultados=dict(conteo),compras_dia=round(conteo["compro"]/len(g),2),
             espera_p90_min=round(w[int(.9*(len(w)-1))],2),
             margen_operativo_mxn=round(sum(float(x["margen"]) for x in g),2),
             **{k:int(sum(float(x[k]) for x in op)) for k in ("tazas_preparadas","tazas_vendidas","tazas_merma","orientados","adelantamientos")},
             horas_tareas=round(sum(float(x[k+"_hecha_s"]) for x in op for k in TAREAS)/3600,2),
             deuda_max_horas=round(max(sum(float(x[k+"_pendiente_s"]) for k in TAREAS) for x in op)/3600,2))
    print(c["id"],out,flush=True)
    return c["id"],out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--raiz",type=Path,default=RAIZ)
    p.add_argument("--workers",type=int,default=1)
    args=p.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        r=dict(pool.map(generar,PERFILES,[args.raiz]*len(PERFILES)))
    (args.raiz/"verdad"/"ricos-resumen.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__": main()
