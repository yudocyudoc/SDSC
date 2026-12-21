import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sdsc.api import Almacen, Malo
from sdsc.generar import escribir
from sdsc.laboratorio import investigar
from sdsc.registros import generar

BASE = json.loads((Path(__file__).parents[1]/"casos/caso-02.json").read_text())
BASE.update(fin="2027-01-10")
APP = dict(BASE, cambios=[dict(tipo="local", desde="2027-01-07", delivery=1)])


class PruebasLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("sdsc.mundo.CALENTAMIENTO", 3):
            cls.t, cls.r = generar(APP)
            cls.control, cls.original = generar(BASE)

    def test_pasado(self):
        for k in self.t:
            def antes(tablas):
                return [x for x in tablas[k] if x["fecha"] < "2027-01-07"]
            self.assertEqual(antes(self.t), antes(self.control), k)
        self.assertFalse(self.control["envios"])

    def test_capacidad_y_conteo(self):
        for x in self.t["salon"]:
            self.assertLessEqual(x["ocupadas"]+x["limpieza"],x["mesas"])
            self.assertLessEqual(x["sentados"],x["plazas"])
            self.assertGreaterEqual(x["sentados"],x["ocupadas"])
        for k in ["sin_mesa","no_se_formo","abandono"]:
            self.assertEqual(sum(x[k] for x in self.t["conteo"]),
                             sum(v["resultado"] == k for v in self.r["visitas"]))
        self.assertTrue(any(x["sin_mesa"] for x in self.t["conteo"]))

    def test_delivery_no_entra_ni_ocupa(self):
        self.assertTrue(self.t["envios"])
        for x in self.t["sensor"]:
            if x["fecha"] >= "2027-01-07":
                self.assertEqual(x["entradas"],0)  # el sensor de fila puede dar falsos positivos
        for x in self.r["salon"]:
            if x["fecha"] >= "2027-01-07":
                self.assertEqual(x["fila"] + x["ocupadas"],0)
        for x in self.r["visitas"]:
            if x["canal"] == "delivery":
                self.assertEqual(x["mesa"],0)
                if x["ticket"]:
                    self.assertGreater(x["viaje_min"],0)
        for _,_,a,b,c in self.r["envios"]:
            self.assertLessEqual(a,b)
            self.assertLess(b,c)

    def test_caja_y_barra_compartida(self):
        tickets = {x[1] for x in self.r["envios"]}
        self.assertTrue(tickets.intersection(b["ticket"] for b in self.r["bebidas"]))
        for x in self.r["gestion"][3:]:
            self.assertEqual(x["ventas"], x["ventas_app"])
            n = sum(e[0]==x["fecha"] for e in self.r["envios"])
            self.assertAlmostEqual(x["gastos_app"], x["ventas_app"]*.25+6*n)
            self.assertAlmostEqual(x["margen"],x["ventas"]-sum(x[k] for k in
                ("variable","nomina","fijo","gastos_app")), delta=.02)
        for _,_,a,b,c,d,e in self.r["inventario"]:
            self.assertAlmostEqual(a+b-c-d,e)

    def test_reaccion_con_retardo(self):
        for hoy, otro in zip(self.r["gestion"],self.r["gestion"][1:]):
            fotos = [x for x in self.r["salon"] if x["fecha"]==hoy["fecha"]][:36]
            self.assertEqual(otro["refuerzo"],max(x["fila"] for x in fotos)>=4)

    @patch("sdsc.mundo.CALENTAMIENTO", 1)
    def test_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)/"casos"
            carpeta.mkdir()
            (carpeta/"caso-02.json").write_text(json.dumps(BASE))
            escribir(BASE,tmp)
            a = Almacen(tmp)
            self.assertGreater(a.consultar("caso-02","salon",{})["total"],0)
            p = dict(caso="caso-02",hasta=BASE["fin"],cambio=APP["cambios"][0])
            exp = a.experimentar(p)
            self.assertGreater(a.consultar("caso-02","envios",{"experimento":exp["id"]})["total"],0)
            for mal in [{"delivery":1.1},{"mesas":[0]},{"adaptar":1}]:
                with self.assertRaises(Malo):
                    a.experimentar(dict(p,cambio=dict(p["cambio"],**mal)))
            with self.assertRaises(Malo):
                a.consultar("caso-02","visitas",{})

    def test_suspension(self):
        with tempfile.TemporaryDirectory() as tmp:
            for k in ("pos","conteo"):
                with (Path(tmp)/(k+".csv")).open("w",newline="") as f:
                    w = csv.DictWriter(f,fieldnames=list(self.t[k][0]))
                    w.writeheader()
                    w.writerows(self.t[k])
            r = investigar(tmp,"parada",7)
            self.assertEqual(r["estado"],"suspendida")
            self.assertTrue(r["seguimiento"])
            self.assertEqual(investigar(tmp,"parada",8)["compatibles"],["ambas"])

    def test_contraste_separado(self):
        from sdsc.inferencia import evaluar
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(evaluar(tmp)["estado"], "suspendida")
            for k in ("pos","canales","salon"):
                with (Path(tmp)/(k+".csv")).open("w", newline="") as f:
                    w = csv.DictWriter(f,fieldnames=list(self.t[k][0]))
                    w.writeheader()
                    w.writerows(self.t[k])
            r = evaluar(tmp, "2027-01-07")
            self.assertEqual(sum(r["observaciones"]),len(self.t["salon"]))
            self.assertEqual(len(r["candidatos"]),8)
            self.assertEqual(evaluar(tmp,"2027-01-07",.0001)["compatibles"],[])
            with self.assertRaises(ValueError):
                evaluar(tmp, "2028-01-01")
