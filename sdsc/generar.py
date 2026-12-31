"""python -m sdsc.generar casos/caso-01.json  →  datos/caso-01/*.csv y verdad/caso-01/*"""
import csv
import gzip
import io
import json
import sys
from pathlib import Path

from . import barrio, pagos
from .registros import TABLAS, EXTRAS, generar


def _csv(filas, columnas):
    s = io.StringIO()
    w = csv.DictWriter(s, columnas, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(filas)
    return s.getvalue().encode()


def escribir(cfg, raiz="."):
    T, R = generar(cfg)
    datos, verdad = Path(raiz, "datos", cfg["id"]), Path(raiz, "verdad", cfg["id"])
    datos.mkdir(parents=True, exist_ok=True)
    verdad.mkdir(parents=True, exist_ok=True)
    if "urbano" in cfg:
        from .urbano import publico
        (datos/"ubicacion.json").write_text(json.dumps(publico(cfg), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    columnas = barrio.COLUMNAS.copy()
    unidades = barrio.UNIDADES.copy()
    if "pagos" in cfg:
        columnas.update(pagos.COLUMNAS)
        unidades.update(pagos.UNIDADES)
        campos = "fecha segundo ticket_id parte medio evento importe propina comision".split()
        (verdad/"movimientos_centavos.csv").write_bytes(_csv(R["movimientos"],campos))
    for k in T:
        cols = columnas[k].split() if k in columnas else (TABLAS | EXTRAS)[k]
        (datos / f"{k}.csv").write_bytes(_csv(T[k], cols))
    if "servicio_real" in R:
        campos = "fecha persona puesto tarea inicio_s fin_s unidades".split()
        (verdad/"servicio_real.csv").write_bytes(_csv(R["servicio_real"], campos))
    if R.get("condicion_real"):
        (verdad/"condicion_real.csv").write_bytes(_csv(R["condicion_real"],list(R["condicion_real"][0])))
    for k,campos in (("abasto_real","fecha insumo caducada en_camino saldo lotes"),
                     ("faltantes_real","fecha segundo persona articulo insumos")):
        if k in R:
            (verdad/f"{k}.csv").write_bytes(_csv(R[k],campos.split()))
    for k,campos in (
        ("surtido_real","fecha segundo cliente canal orden pagado solicitado ofrecido elegido"),
        ("experiencia_surtido_real","fecha segundo cliente canal pedidas faltantes ofertas sustituidas omitidas pago_observado compromiso severidad desconfianza_inicio desconfianza_fin primer_articulo agotados"),
        ("surtido_diario","fecha pedidas faltantes ofertas sustituidas omitidas sustituciones_pagadas desconfianza_media poblacion_con_desconfianza")):
        if k in R:
            (verdad/f"{k}.csv").write_bytes(_csv(R[k],campos.split()))
    if R.get("operacion"):
        (verdad/"operacion.csv").write_bytes(_csv(R["operacion"],list(R["operacion"][0])))
    if R.get("incidentes"):
        (verdad/"incidentes.csv").write_bytes(_csv(R["incidentes"],["fecha","segundo","minutos","que"]))
    if "calle" in R:
        (verdad/"calle.csv").write_bytes(_csv(R["calle"], ["fecha","segundo","personas"]))
        (datos/"unidades.json").write_text(json.dumps(unidades,ensure_ascii=False,indent=2),encoding="utf-8")
    if R.get("gestion"):
        (verdad / "gestion.csv").write_bytes(_csv(R["gestion"], list(R["gestion"][0])))
    v = [{**x, **{c: None if x[c] is None else round(x[c], 2) for c in ("llega", "atiende", "paga", "entrega", "espera_min")}} for x in R["visitas"]]
    (verdad / "visitas.csv.gz").write_bytes(gzip.compress(_csv(v, list(v[0]) if v else ["dia","persona","resultado"]), mtime=0))
    dias = [{**x, "habito_medio": round(x["habito_medio"], 5), "espera_recordada_min": round(x["espera_recordada_min"], 3)} for x in R["dias"]]
    (verdad / "estados_diarios.csv").write_bytes(_csv(dias, ["fecha", "recurrentes", "espera_recordada_min", "habito_medio"]))
    cols = ["fecha", "insumo", "inicial", "entra", "consumo", "merma", "final"]
    (verdad / "inventario_real.csv").write_bytes(_csv([dict(zip(cols, [a, b] + [round(x, 3) for x in c])) for a, b, *c in R["inventario"]], cols))
    return {k: len(x) for k, x in T.items()}


if __name__ == "__main__":
    for ruta in sys.argv[1:] or ["casos/caso-01.json"]:
        cfg = json.loads(Path(ruta).read_text(encoding="utf-8"))
        print(cfg["id"], escribir(cfg))
