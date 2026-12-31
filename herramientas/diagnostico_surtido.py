"""Diagnóstico público: 2 mundos de escasez, 2 memorias, 3 políticas."""
import hashlib
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from sdsc.abasto import variante as abasto
from sdsc.surtido import variante
from sdsc.mundo import simular


def run(args):
    zona, memoria, brazo = args
    c=variante(abasto(json.loads(Path(f"casos/vivo-{zona}.json").read_text()),"caducidad_larga"),"ambos")
    c["fin"]="2024-03-31"
    c["surtido"].update(ofrecer_alternativas=False,peso_retorno=memoria)
    periodo=dict(desde="2024-02-01",hasta="2024-02-14")
    if brazo!="control":
        if zona=="roma":
            c["cambios"].append(dict(tipo="abasto",pan_factor=.4,**periodo))
        else:
            c["cambios"].append(dict(tipo="proveedor",insumo="leche_ml",surtido=.25,retraso=1,**periodo))
    if brazo=="oferta":
        c["cambios"].append(dict(tipo="surtido",ofrecer_alternativas=True,**periodo))
    r=simular(c)
    pref={k:[v for v in r[k] if v.get("fecha",v.get("dia",""))<"2024-02-01"]
          for k in ("visitas","surtido_real","surtido_diario","abasto_real")}
    huella=hashlib.sha256(json.dumps(pref,sort_keys=True,default=lambda x:x.item()).encode()).hexdigest()
    cohorte={x["cliente"] for x in r["visitas"] if x["dia"]<"2024-02-01" and x["resultado"]=="compro"}
    out=[]
    for a,b in (("2024-01-01","2024-01-31"),("2024-02-01","2024-02-14"),
                ("2024-02-15","2024-02-29"),("2024-03-01","2024-03-31")):
        d=[x for x in r["surtido_diario"] if a<=x["fecha"]<=b]
        v=[x for x in r["visitas"] if a<=x["dia"]<=b]
        g=[x for x in r["gestion"] if a<=x["fecha"]<=b]
        compras=[x for x in v if x["resultado"]=="compro"]
        out.append(dict(desde=a,hasta=b,visitas=len(v),compras=len(compras),
                         ventas=round(sum(x["ventas"] for x in g),2),
                         margen=round(sum(x["margen"] for x in g),2),
                         cohorte_enero_regreso=len({x["cliente"] for x in compras}&cohorte),
                         **{k:sum(x[k] for x in d) for k in ("pedidas","faltantes","ofertas","sustituidas","omitidas","sustituciones_pagadas")},
                         desconfianza_fin=round(d[-1]["desconfianza_media"],5),
                         poblacion_con_desconfianza=d[-1]["poblacion_con_desconfianza"]))
    return dict(zona=zona,peso_memoria=memoria,brazo=brazo,huella_enero=huella,
                n_cohorte_enero=len(cohorte),periodos=out)


if __name__=="__main__":
    casos=[(z,m,b) for z in ("roma","reforma") for m in (0.,3.) for b in ("control","escasez","oferta")]
    with ProcessPoolExecutor(max_workers=4) as pool:
        r=[]
        for x in pool.map(run,casos):
            r.append(x)
            print(json.dumps(x,ensure_ascii=False),flush=True)
    for j in range(0,len(r),3):
        assert len({x["huella_enero"] for x in r[j:j+3]})==1
