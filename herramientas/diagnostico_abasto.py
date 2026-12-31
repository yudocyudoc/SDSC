"""Diagnóstico público, no ciego: política de pan y sensibilidad de caducidad."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
from sdsc.abasto import variante
from sdsc.mundo import simular


def run(args):
    zona,escenario,factor = args
    c=variante(json.loads(Path(f"casos/vivo-{zona}.json").read_text()),escenario)
    c["fin"]="2024-02-29"
    if factor != 1:
        c["cambios"].append(dict(tipo="abasto",desde="2024-02-01",pan_factor=factor))
    r=simular(c)
    prefix={k:[v for v in r[k] if v.get("fecha",v.get("dia",""))<"2024-02-01"]
            for k in ("visitas","abasto_real","faltantes_real","pedidos_insumos")}
    huella=hashlib.sha256(json.dumps(prefix,sort_keys=True,default=lambda x:x.item()).encode()).hexdigest()
    m="2024-02"
    inv=[x for x in r["inventario"] if x[0].startswith(m)]
    falt=[x for x in r["faltantes_real"] if x["fecha"].startswith(m)]
    traza=[x for x in r["abasto_real"] if x["fecha"].startswith(m)]
    gestion=[x for x in r["gestion"] if x["fecha"].startswith(m)]
    compras=[x for x in r["visitas"] if x["dia"].startswith(m) and x["resultado"]=="compro"]
    return dict(zona=zona,escenario=escenario,pan_factor=factor,huella_enero=huella,
        compras=len(compras),ventas=round(sum(x["ventas"] for x in gestion),2),
        margen=round(sum(x["margen"] for x in gestion),2),
        pan_recibido=int(sum(x[3] for x in inv if x[1].endswith("_pza"))),
        pan_merma=int(sum(x[5] for x in inv if x[1].endswith("_pza"))),
        faltantes_pan=sum(any(k.endswith("_pza") for k in x["insumos"].split(";")) for x in falt),
        faltantes_leche=sum("leche_ml" in x["insumos"].split(";") for x in falt),
        caducada_leche_L=round(sum(x["caducada"] for x in traza if x["insumo"]=="leche_ml")/1000,2),
        caducada_avena_L=round(sum(x["caducada"] for x in traza if x["insumo"]=="avena_ml")/1000,2))


if __name__=="__main__":
    ensayos=[(z,"caducidad_larga",p) for z in ("roma","reforma") for p in (1,.7,1.3)]
    ensayos += [(z,"caducidad_corta",1) for z in ("roma","reforma")]
    with ProcessPoolExecutor(max_workers=4) as pool:
        r=[]
        for x in pool.map(run,ensayos):
            r.append(x)
            print(json.dumps(x,ensure_ascii=False),flush=True)
    for a in (r[:3],r[3:6]):
        assert len({x["huella_enero"] for x in a})==1
