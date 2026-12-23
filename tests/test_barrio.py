import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from sdsc import barrio, mundo
from sdsc.prueba import Sesion
from sdsc.registros import generar

BASE = json.loads((Path(__file__).parent.parent/"casos/barrio-01.json").read_text(encoding="utf-8"))


def ejecutar(**local):
    cfg = copy.deepcopy(BASE)
    cfg["local"].update(local)
    cfg["fin"] = "2027-01-17"
    with patch.object(mundo,"CALENTAMIENTO",4):
        return generar(cfg)


class Barrio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t, cls.r = ejecutar()

    def test_conversion(self):
        v = self.r["visitas"]
        self.assertGreater(sum(x["personas"] for x in self.r["calle"]), sum(x["grupo"] for x in v))
        self.assertGreater(sum(x["grupo"] for x in v),len(v))
        self.assertEqual(sum(x["resultado"]=="compro" for x in v),len({x[1] for x in self.r["lineas"]}))
        self.assertTrue(all("08:"<=x["hora"]<"10:" for x in self.t["muestra"]))

    def test_menu_y_existencias(self):
        self.assertEqual(set(x[3] for x in self.r["lineas"]),set(barrio.CARTA))
        self.assertTrue(all(x["articulo"] in barrio.CARTA for x in self.t["pos"]))
        for _,_,a,b,c,d,e in self.r["inventario"]:
            self.assertAlmostEqual(a+b-c-d,e)
            self.assertGreaterEqual(e,0)

    def test_margen_sensible_a_cafe(self):
        g = self.r["gestion"][0]
        p = copy.deepcopy(BASE["barrio"])
        p["costos"]["cafe_g"] += .1
        inv = [x for x in self.r["inventario"] if x[0]==g["fecha"]]
        nuevo = dict(g)
        barrio.costear(nuevo,p,inv,[x for x in self.r["lineas"] if x[0]==g["fecha"]])
        cafe = sum(x[4]+x[5] for x in inv if x[1]=="cafe_g")
        self.assertAlmostEqual(g["margen"]-nuevo["margen"],.1*cafe,delta=.02)

    def test_delivery(self):
        t,r = ejecutar(delivery=1.)
        self.assertEqual(len(t["terminal"]),0)
        self.assertFalse(t["muestra"])
        self.assertEqual(sum(x["entradas"] for x in t["sensor"]),0)
        self.assertGreater(len(t["envios"]),0)
        self.assertGreater(sum(x["peatones"] for x in t["banqueta"]),0)
        self.assertTrue(all(x["canal"]=="delivery" for x in r["visitas"]))

    def test_custodia_y_cruce(self):
        sesion = Sesion(BASE,":memory:",motor=lambda cfg:(self.t,self.r))
        self.addCleanup(sesion.db.close)
        for tabla in ("entrevista","muestra","terminal"):
            sesion.medir(tabla, dict(dias=2,desde=8,hasta=10) if tabla=="muestra" else None)
            json.dumps(sesion.leer(tabla),allow_nan=False)
        self.assertEqual(sesion.resumen()["saldo"],1)
        with self.assertRaises(ValueError):
            sesion.medir("banqueta",dict(dias=1,desde=8,hasta=10))
        self.assertTrue({x["ticket_id"] for x in sesion.leer("pos")} &
                        {x["ticket_id"] for x in sesion.leer("terminal")})
        self.assertNotIn("calle",sesion.resumen()["tarifas"])

    def test_observacion_independiente(self):
        cfg = copy.deepcopy(BASE)
        cfg["barrio"]["muestreo"] = 0
        cfg["fin"] = "2027-01-17"
        with patch.object(mundo,"CALENTAMIENTO",4):
            t,r = generar(cfg)
        self.assertFalse(t["muestra"])
        self.assertEqual(r["lineas"],self.r["lineas"])
        self.assertEqual(t["pos"],self.t["pos"])
