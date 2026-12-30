import copy
import json
import unittest
from pathlib import Path
from sdsc.mundo import simular
from sdsc.operacion import Lote, Deuda, TAREAS, validar

RAIZ=Path(__file__).resolve().parents[1]
def caso(z="reforma"):
    c=json.loads((RAIZ/"casos"/f"rico-{z}.json").read_text())
    c["fin"]="2024-01-05"
    c["personas"]=900
    return c

class Operacion(unittest.TestCase):
    def test_lote_caducidad_y_balance(self):
        p=caso()["operacion"]["lote"]
        l=Lote(p);l.iniciar();l.listo(100)
        self.assertEqual(l.disponible(100),p["tazas"])
        l.vender(101)
        self.assertEqual(l.disponible(100+p["vida_min"]*60),0)
        l.cierre()
        self.assertEqual((l.vendidas,l.merma),(1,p["tazas"]-1))

    def test_deuda_persiste_y_no_crea_minutos(self):
        d=Deuda()
        p=caso()["operacion"]["tareas"]
        d.abrir(p)
        d.tomar("caja",60)
        d.comprobar()
        anterior=d.pendiente.copy()
        d.abrir(p)
        self.assertEqual(d.inicial,anterior)
        d.comprobar()

    def test_validacion(self):
        for z in ("reforma","del-valle","universitaria","roma","hospital"):
            validar(caso(z)["operacion"])
        p=caso()["operacion"]
        p["lote"]["sustitucion"]=1.01
        with self.assertRaises(ValueError): validar(p)

    def test_balance_y_prefijo_causal(self):
        c=caso()
        c["operacion"]["lote"]["sustitucion"]=1
        b=copy.deepcopy(c)
        b["cambios"].append(dict(tipo="operacion",desde="2024-01-04",lote=dict(activo=False)))
        a,r=simular(c),simular(b)
        self.assertEqual(a["operacion"][:3],r["operacion"][:3])
        self.assertEqual(a["gestion"][:3],r["gestion"][:3])
        self.assertTrue(all(x["tazas_preparadas"]==x["tazas_vendidas"]+x["tazas_merma"] for x in a["operacion"]))
        self.assertEqual(sum(x["tazas_vendidas"] for x in a["operacion"]),sum(x[3]=="cafe_del_dia" for x in a["lineas"]))
        self.assertEqual(sum(x["tazas_preparadas"] for x in r["operacion"][3:]),0)
        for _,_,i,e,co,m,z in a["inventario"]: self.assertAlmostEqual(i+e-co-m,z,places=5)
        self.assertTrue(all(v["espera_min"] is not None and v["espera_percibida_min"]>=0 for v in a["visitas"]))

    def test_apagado_no_altera_operacion_anterior(self):
        c=caso()
        b=copy.deepcopy(c)
        del b["operacion"]
        b["cambios"]=[x for x in b["cambios"] if x["tipo"]!="operacion"]
        o=c["operacion"]
        o["lote"]["activo"]=False;o["orientacion"]["activo"]=False
        o["justicia"]["penalizacion_min"]=0
        o["tareas"]["minutos_dia"]=dict.fromkeys(TAREAS,0)
        a,r=simular(c),simular(b)
        for k in ("lineas","gestion","turnos","fila","inventario"): self.assertEqual(a[k],r[k],k)
