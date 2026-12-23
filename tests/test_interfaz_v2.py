import json
from pathlib import Path
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from sdsc.prueba import Sesion


class Interfaz(unittest.TestCase):
    def setUp(self):
        p = patch("sdsc.mundo.CALENTAMIENTO", 2)
        p.start()
        self.addCleanup(p.stop)
        self.cfg = json.loads(Path("casos/barrio-pagos.json").read_text())
        self.cfg["negocio_declarado"] = dict(costo_turno=300, privado="oculto")
        self.cfg.update(fin="2027-01-10", interfaz_personal=2,
                        candidatos=[dict(declaracion="un año", experiencia={"leche": 123456})],
                        fichas={"E03":dict(competencias=[dict(tarea="leche",nivel=3,revision="2027-01-01")])})
        self.s = Sesion(self.cfg, ":memory:", presupuesto=20)
        self.addCleanup(self.s.db.close)

    def test_planes(self):
        s = self.s
        for k in ("cronometro", "pico"):
            s.medir(k, dict(dias=2, desde=8, hasta=12, fechas=["2027-01-11"]))
            self.assertEqual(s.leer(k), [])
        s.avanzar(dict(accion="observar", dias=2, prediccion="sin cambio"))
        self.assertEqual(len(s.leer("pico")), 48)
        self.assertTrue(all(x["miran"] is None for x in s.leer("pico")))
        self.assertEqual({r["actividad"] for r in s.leer("cronometro")},{"cobro","preparacion"})
        self.assertTrue(all(x["fecha"]=="2027-01-11" and x["minutos"]>0 for x in s.leer("cronometro")))
        s.medir("entrevista")
        self.assertIn("cabe_otra_en_barra", [r["pregunta"] for r in s.leer("entrevista")])

    def test_relevo_y_tutoria(self):
        s = self.s
        for k in ("competencias", "declaraciones", "movimientos_personal", "capacitacion"):
            s.medir(k)
        self.assertEqual(s.leer("competencias")[0]["nivel"],3)
        self.assertNotIn("123456",json.dumps(s.resumen()))
        s.avanzar(dict(accion="sustituir", dias=1, prediccion="más espera",
                       plan=dict(codigo="T2", candidato="C0", fecha="2027-01-11")))
        self.assertEqual(s.leer("competencias"),[])
        self.assertEqual(s.resumen()["personal"]["candidatos"],[])
        self.assertEqual(len(s.leer("movimientos_personal")),2)
        self.assertIn("un año",json.dumps(s.leer("declaraciones"),ensure_ascii=False))
        s.avanzar(dict(accion="capacitar", dias=1, prediccion="baja la capacidad",
                       plan=dict(tutor="T1",aprendiz="T2",tarea="leche",minutos=15,fecha="2027-01-12")))
        self.assertEqual(s.leer("capacitacion")[0]["aprendiz"], "T2")
        self.assertNotIn("__alta",json.dumps(s.leer("capacitacion")))
        self.assertNotIn("incidencias",s.resumen()["tarifas"])

    def test_atomico(self):
        s = self.s
        antes = s.resumen()
        self.assertEqual(antes["personal"]["negocio"]["costo_turno"],300)
        self.assertNotIn("oculto",json.dumps(antes))
        p = dict(codigo="T2", candidato="C0", fecha="2027-01-11")
        for plan in (dict(p, experiencia={}), dict(p,fecha="2027-01-09"),dict(p,candidato="C4")):
            with self.assertRaises(ValueError):
                s.avanzar(dict(accion="sustituir",dias=1,prediccion="x",plan=plan))
        with self.assertRaises(ValueError):
            s.avanzar(dict(accion="capacitar",dias=1,prediccion="x",
                           plan=dict(fecha=p["fecha"],tutor="T0",aprendiz="T0",tarea="leche",minutos=10)))
        self.assertEqual(antes,s.resumen())

    def test_version(self):
        with TemporaryDirectory() as tmp:
            ruta = str(Path(tmp)/"db")
            cfg = dict(self.cfg)
            del cfg["interfaz_personal"]
            s = Sesion(cfg,ruta)
            self.addCleanup(s.db.close)
            self.assertNotIn("pico",s.resumen()["tarifas"])
            with self.assertRaises(ValueError):
                s.avanzar(dict(accion="capacitar",dias=1,prediccion="x",plan={}))
            with self.assertRaises(ValueError):
                Sesion(self.cfg,ruta)
