import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sdsc import abasto
from sdsc.api import Almacen, Malo
from sdsc.generar import escribir
from sdsc.registros import generar
from sdsc.prueba import Sesion

RAIZ = Path(__file__).resolve().parents[1]


def caso(escenario="caducidad_corta"):
    c=abasto.variante(json.loads((RAIZ/"casos/vivo-roma.json").read_text()),escenario)
    c.update(fin="2024-01-10")
    return c


class Abasto(unittest.TestCase):
    def test_fefo_y_caducidad(self):
        l=abasto.Lotes(2,10,0)
        l.recibir(1,10)
        l.consumir(7)
        self.assertEqual(l.caducar(2),3)
        self.assertEqual(l.total,10)
        self.assertEqual(l.caducar(3),10)
        self.assertEqual(l.total,0)

    def test_posicion_y_extremos(self):
        self.assertEqual(abasto.pedir(2,3,8,12),7)
        self.assertEqual(abasto.pedir(2,8,8,12),0)
        self.assertEqual(abasto.pedir(0,0,8,12),12)
        for p in ({"vida_leche_dias":-1},{"pan_factor":0},{"meta_factor":.5},{"x":3}):
            with self.assertRaises(ValueError):
                abasto.validar(p)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_balance_y_pasado(self):
        c=caso()
        t,r=generar(c)
        d=dict(c,cambios=c["cambios"]+[dict(tipo="abasto",desde="2024-01-06",pan_factor=.5)])
        u,s=generar(d)
        for k in t:
            if k=="entrevista": continue
            self.assertEqual([x for x in t[k] if x["fecha"]<"2024-01-06"],
                             [x for x in u[k] if x["fecha"]<"2024-01-06"],k)
        previo={}
        for f,k,i,e,v,m,z in r["inventario"]:
            self.assertAlmostEqual(i+e-v-m,z,places=5)
            self.assertGreaterEqual(z,-1e-8)
            if k in previo: self.assertAlmostEqual(previo[k],i,places=5)
            previo[k]=z
        self.assertTrue(any(x["caducada"]>0 for x in r["abasto_real"]))
        self.assertTrue(t["pedidos_insumos"])
        self.assertNotIn("abasto_real",t)
        self.assertNotIn("faltantes_real",t)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_api_local(self):
        c=caso()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"casos").mkdir()
            (root/"casos"/(c["id"]+".json")).write_text(json.dumps(c))
            escribir(c,tmp)
            a=Almacen(tmp)
            cap=a.capacidades(c["id"])
            self.assertIn("pedidos_insumos",cap["fuentes"])
            self.assertIn("observacion",cap["fuentes"])
            self.assertIn("abasto",cap["cambios"])
            self.assertEqual(a.resumen()[0]["tablas"]["entrevista"]["desde"],None)
            self.assertGreater(a.consultar(c["id"],"pedidos_insumos",{})["total"],0)
            for tabla in ("abasto_real","faltantes_real","condicion_real"):
                with self.assertRaises(Malo): a.consultar(c["id"],tabla,{})
            with self.assertRaises(Malo): a.consultar(c["id"],"entrevista",{"desde":"2024-01-01"})
            with self.assertRaises(Malo):
                a.experimentar(dict(caso=c["id"],hasta=c["fin"],cambio=dict(tipo="abasto",desde=c["inicio"],vida_leche_dias=90)))
            e=a.experimentar(dict(caso=c["id"],hasta=c["fin"],cambio=dict(tipo="abasto",desde="2024-01-06",pan_factor=.5)))
            self.assertTrue(a.consultar(c["id"],"pedidos_insumos",{"experimento":e["id"]})["filas"])

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_custodio_paga_y_avanza(self):
        c=caso()
        with tempfile.TemporaryDirectory() as tmp:
            a=Sesion(c,str(Path(tmp)/"sesion.db"))
            try:
                self.assertIn("pedidos_insumos",a.resumen()["tarifas"])
                with self.assertRaises(ValueError): a.leer("pedidos_insumos")
                a.medir("pedidos_insumos")
                antes=a.leer("pedidos_insumos")
                self.assertEqual(a.resumen()["saldo"],5)
                a.medir("pedidos_insumos")
                self.assertEqual(a.resumen()["saldo"],5)
                with self.assertRaises(ValueError): a.medir("faltantes_real")
                with self.assertRaises(ValueError):
                    a.avanzar(dict(accion="abasto",dias=2,prediccion="x",plan={"vida_leche_dias":90}))
                a.avanzar(dict(accion="abasto",dias=2,prediccion="menos pan",plan={"pan_factor":.5}))
                self.assertEqual(antes,a.leer("pedidos_insumos")[:len(antes)])
                self.assertEqual(a.resumen()["cupo"],1)
            finally:
                a.db.close()

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_historico_no_expone_nueva_fuente(self):
        c=caso("historico")
        t,r=generar(c)
        self.assertNotIn("pedidos_insumos",t)
        self.assertNotIn("faltantes_real",r)
        with tempfile.TemporaryDirectory() as tmp:
            a=Sesion(c,str(Path(tmp)/"sesion.db"))
            try:
                self.assertNotIn("inventario",a.resumen()["tarifas"])
                self.assertNotIn("pedidos_insumos",a.resumen()["tarifas"])
            finally:
                a.db.close()


if __name__=="__main__":
    unittest.main()
