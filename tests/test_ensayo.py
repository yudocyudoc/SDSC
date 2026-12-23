import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from sdsc.prueba import Sesion
from sdsc import ensayo
from sdsc.registros import generar


class Limites(unittest.TestCase):
    def setUp(self):
        p = patch("sdsc.mundo.CALENTAMIENTO", 2)
        p.start()
        self.addCleanup(p.stop)
        self.cfg = json.loads(Path("casos/barrio-pagos.json").read_text())
        self.cfg.update(fin="2027-01-10", interfaz_personal=2, ensayo="contratacion_v2",
                        negocio_declarado={"horas_minimas_turno":4}, opciones_ensayo=[
                            dict(accion="contratar", puesto="caja", inicio=8, fin=12),
                            dict(accion="reasignar", codigo="T2", puesto="caja", inicio=8, fin=10),
                            dict(accion="mover_turno", codigo="T2", puesto="barra", inicio=12, fin=18)])
        self.s = Sesion(self.cfg, ":memory:", presupuesto=40,cupo=99)
        self.addCleanup(self.s.db.close)

    def test_limites(self):
        s = self.s
        antes = s.resumen()
        self.assertEqual((antes["saldo"], antes["cupo"], antes["dias_restantes"]), (12,4,28))
        self.assertEqual(set(antes["tarifas"]), ensayo.FUENTES)
        for k in ("observacion", "competencias", "capacitacion", "muestra"):
            with self.assertRaises(ValueError):
                s.medir(k)
        for a in ("capacitar","sustituir","descuento","estacion_extra","caja_rapida"):
            with self.assertRaises(ValueError):
                s.avanzar(dict(dias=2,accion=a,prediccion="x",**({"plan":{}} if a in ("capacitar","sustituir") else {})))
        for f,h in (("2027-01-11",9),("2027-01-17",8)):
            with self.assertRaises(ValueError):
                s.avanzar(dict(dias=7,accion="contratar",prediccion="x",
                               plan=dict(puesto="caja",inicio=h,fin=12,fechas=[f])))
        self.assertEqual(s.resumen(),antes)

    @patch("sdsc.prueba.secrets.randbits", return_value=126)
    def test_aprendizaje_basico(self, _azar):
        s = self.s
        for k in ("pico","cronometro"):
            s.medir(k,dict(dias=2,desde=8,hasta=12))
        s.avanzar(dict(dias=2,accion="contratar",prediccion="bajará la fila",
                       plan=dict(inicio=8,fin=12,puesto="caja",fechas=["2027-01-11"])))
        self.assertTrue(s.leer("cronometro"))
        self.assertNotIn("turnos", s.datos)
        with self.assertRaises(ValueError):
            s.leer("turnos")
        p = s.resumen()["personal"]
        self.assertEqual([r["fecha"] for r in p["nomina_extra"]], ["2027-01-11"])
        self.assertGreater(p["nomina_extra"][0]["mxn"], 0)
        self.assertTrue(s.leer("pico"))
        self.assertTrue(all(r["miran"] is None for r in s.leer("pico")))
        cfg = s.estado["cfg"]
        self.assertNotIn("aprendizaje", cfg)
        v1 = dict(cfg, interfaz_personal=1)
        del v1["ensayo"]
        self.assertEqual(generar(cfg)[1]["gestion"], generar(v1)[1]["gestion"])
        self.assertEqual(s.resumen()["dias_restantes"],26)
        with self.assertRaises(ValueError):
            s.avanzar(dict(dias=27,accion="observar",prediccion="x"))
        with self.assertRaises(ValueError):
            s.medir("pico",dict(dias=27,desde=8,hasta=12))

    def test_persistencia(self):
        with TemporaryDirectory() as tmp:
            db = str(Path(tmp)/"s.db")
            s = Sesion(self.cfg, db)
            s.medir("sensor")
            s.avanzar(dict(dias=1,accion="observar",prediccion="x"))
            antes = s.resumen()
            s.db.close()
            s = Sesion(self.cfg, db)
            self.assertEqual(s.resumen(),antes)
            s.db.close()
            with self.assertRaises(ValueError):
                Sesion(dict(self.cfg, ensayo=None), db)
