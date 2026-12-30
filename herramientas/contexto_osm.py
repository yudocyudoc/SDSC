"""Captura reproducible de objetos geográficos (no aforo, no censo).

No guarda nombres, domicilios ni identificadores de personas. Cada objeto
OSM etiquetado cuenta una vez por categoría; un establecimiento puede estar
mapeado como nodo y polígono, por lo que no se equipara a negocios únicos.
Uso desde la raíz: python herramientas/contexto_osm.py --descargar
"""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from collections import Counter

RAIZ=Path(__file__).resolve().parents[1]
ZONAS=("reforma","del-valle","universitaria","roma","hospital")

def resumir(raw):
    root=ET.fromstring(raw)
    if root.tag!="osm":
        raise ValueError("No es un extracto OSM")
    total=Counter()
    for obj in root:
        if obj.tag not in ("node","way","relation"):
            continue
        t={x.get("k"):x.get("v") for x in obj.findall("tag")}
        a=t.get("amenity")
        if a=="cafe": total["cafe"]+=1
        if a in {"restaurant","fast_food","food_court"}: total["alimentacion_otros"]+=1
        if "office" in t or t.get("building")=="office": total["oficinas"]+=1
        if a in {"university","college","school"}: total["educacion"]+=1
        if a in {"hospital","clinic","doctors"} or t.get("healthcare") in {"hospital","clinic","doctor"}: total["salud"]+=1
        if t.get("highway")=="bus_stop" or t.get("public_transport") in {"stop_position","platform","station"} or t.get("railway") in {"station","subway_entrance"}: total["transporte"]+=1
    return {k:total[k] for k in ["cafe","alimentacion_otros","oficinas","educacion","salud","transporte"]}

def descargar(zona):
    w=json.loads((RAIZ/"contexto"/f"{zona}.json").read_text())
    lat,lon=w["punto_solicitado"]
    bbox=[round(x,6) for x in (lon-.003,lat-.003,lon+.003,lat+.003)]
    url="https://api.openstreetmap.org/api/0.6/map?"+urlencode({"bbox":",".join(map(str,bbox))})
    req=Request(url,headers={"User-Agent":"SDSC-research-context/1.0 (github.com/yudocyudoc/SDSC)"})
    with urlopen(req,timeout=45) as f:
        raw=f.read()
    out=dict(fuente=url,consultado=date.today().isoformat(),licencia="OpenStreetMap contributors, ODbL 1.0",
             bbox=bbox,sha256_extraccion=hashlib.sha256(raw).hexdigest(),
             unidad="objetos OSM etiquetados, no establecimientos únicos",
             conteos=resumir(raw))
    (RAIZ/"contexto"/f"{zona}-osm.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return zona,out["conteos"]

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--descargar",action="store_true",required=True)
    parser.parse_args()
    with ThreadPoolExecutor(max_workers=2) as ex:
        for resultado in ex.map(descargar,ZONAS):
            print(resultado)
