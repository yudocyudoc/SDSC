"""Diagnóstico público, no ciego, de Roma en 2024. Ejecutar desde la raíz: python -m herramientas.diagnostico_clientela."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from sdsc.clientela import variante
from sdsc.mundo import simular
def run(e):
    c=variante(json.loads(Path("casos/vivo-roma.json").read_text()),e)
    c["fin"]="2024-02-25"; c["cambios"]=[]
    corte="2024-01-29"
    otra=dict(c,cambios=[dict(tipo="local",desde=corte,hasta="2024-02-11",demora_caja=3*c["local"]["demora_caja"])])
    a,b=simular(c),simular(otra)
    def period(r,lo,hi):
        vs=[v for v in r["visitas"] if lo<=v["dia"]<=hi and v["canal"]!="delivery"]
        x=Counter(v["resultado"] for v in vs)
        return dict(visitas=len(vs),compro=x["compro"],no_se_formo=x["no_se_formo"],abandono=x["abandono"],sin_mesa=x["sin_mesa"])
    hist=lambda r: [v for v in r["visitas"] if v["dia"]<corte]
    assert hist(a)==hist(b)
    return e,period(a,corte,"2024-02-11"),period(b,corte,"2024-02-11"),period(a,"2024-02-12","2024-02-25"),period(b,"2024-02-12","2024-02-25")
if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run,["historico","sin_retorno_operativo","retorno_debil","retorno_fuerte"]): print(json.dumps(r),flush=True)
