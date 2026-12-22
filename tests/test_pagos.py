import json
from collections import defaultdict
from pathlib import Path
import unittest
from unittest.mock import patch

from sdsc import pagos
from sdsc.prueba import Sesion
from sdsc.registros import generar

def caso(**opciones):
    c = json.loads((Path(__file__).parents[1]/"casos/barrio-pagos.json").read_text(encoding="utf-8"))
    c["fin"] = "2027-01-13"
    c["pagos"].update(opciones)
    return c


class Pagos(unittest.TestCase):
    def setUp(self):
        p = patch("sdsc.mundo.CALENTAMIENTO",3)
        p.start()
        self.addCleanup(p.stop)

    def test_partes_y_propinas(self):
        t,r = generar(caso(dividir=1,propina=1,cancelar=0,devolver=0))
        real, pagos_por_ticket = defaultdict(int), defaultdict(int)
        for _,tk,_,_,precio,*_ in r["lineas"]:
            real[tk]+=precio*100
        for x in r["movimientos"]:
            if x["evento"]=="cobro":
                pagos_por_ticket[x["ticket_id"]]+=x["importe"]
        self.assertEqual(real,pagos_por_ticket)
        self.assertTrue(any(x["parte"]>1 for x in t["cobros"]))
        self.assertTrue(all(x["propinas"]>0 for x in r["gestion"]))
        for g in r["gestion"]:
            self.assertAlmostEqual(g["margen"],g["ventas"]+g["ajuste_caja"]-g["nomina"]-g["fijo"]-g["variable"])

    def test_cancelacion_revierte_stock(self):
        t,r = generar(caso(tarjeta=1,sin_red=True,rescate=0,cancelar=0))
        self.assertTrue(t["terminal"])
        self.assertFalse(t["banco"] or t["pos"] or t["cobros"] or r["lineas"])
        self.assertTrue(all(x[4]==0 for x in r["inventario"]))
        self.assertTrue(all(v["resultado"]=="cancelado" for v in r["visitas"]))

    def test_rescate_y_corte(self):
        t,r = generar(caso(tarjeta=1,rechazo=1,rescate=1,error_caja=1))
        self.assertFalse(t["banco"])
        self.assertEqual({x["medio"] for x in t["cobros"]},{"efectivo"})
        for g,c in zip(r["gestion"],t["cortes"]):
            self.assertEqual(c["contado"],c["fondo"]+g["ventas_netas"]+g["ajuste_caja"])

    def test_devolucion(self):
        t,r = generar(caso(devolver=1,tarjeta=1,rechazo=0))
        self.assertTrue(all(g["ventas_netas"]==0 and g["propinas"]==0 and
                            g["terminal"]>0 and g["insumos"]>0 for g in r["gestion"]))
        self.assertTrue(all(x["importe"]<0 for x in t["banco"]))

    def test_pos_perdido(self):
        c = caso(tarjeta=1,rechazo=0)
        c["cambios"]=[dict(tipo="registro",desde=c["inicio"],fraccion_perdida=1)]
        t,r = generar(c)
        self.assertFalse(t["pos"] or t["cobros"])
        self.assertTrue(t["terminal"] and t["banco"] and r["lineas"])

    def test_banco_y_fechas(self):
        t,r = generar(caso())
        self.assertEqual(pagos.abono("2027-01-08",2),"2027-01-12")
        for b in t["banco"]:
            self.assertLessEqual(b["fecha"],"2027-01-13")
            importe = sum(x["importe"]+x["propina"]-x["comision"] for x in t["terminal"]
                          if x["fecha"]==b["origen"] and x["medio"]==b["medio"]
                          and x["evento"] in ("cobro","devolucion"))
            self.assertAlmostEqual(b["importe"],importe)

    def test_app(self):
        c = caso()
        c["local"]["delivery"]=1.
        t,r = generar(c)
        self.assertFalse(t["terminal"])
        self.assertTrue(t["banco"])
        for b in t["banco"]:
            g = next(x for x in r["gestion"] if x["fecha"]==b["origen"])
            self.assertAlmostEqual(b["importe"],.7*g["ventas_app"])

    def test_api_y_avance(self):
        s = Sesion(caso(),":memory:")
        self.addCleanup(s.db.close)
        for k in ("terminal","banco","cobros","cortes"):
            s.medir(k)
        self.assertEqual(s.resumen()["saldo"],0)
        cobros = {x["ticket_id"] for x in s.leer("cobros")}
        self.assertEqual(cobros,{x["ticket_id"] for x in s.leer("pos")})
        antes = s.leer("banco")
        s.avanzar(dict(dias=3,accion="observar",prediccion="abonos pendientes"))
        self.assertEqual(s.leer("banco")[:len(antes)],antes)
        self.assertTrue(any(x["origen"]<="2027-01-13"<x["fecha"] for x in s.leer("banco")))
