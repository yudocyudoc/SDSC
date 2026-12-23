import json
import unittest
from pathlib import Path
from unittest.mock import patch

from sdsc.aprendizaje import Equipo
from sdsc.mundo import simular
from sdsc.prueba import Sesion


def caso():
    cfg = json.loads(Path("casos/barrio-pagos.json").read_text())
    cfg["fin"] = "2027-01-09"
    cfg["aprendizaje"] = dict(
        altas=[dict(fecha="2027-01-06", plaza="E03", persona="N1")],
        tutorias=[dict(fecha="2027-01-06", tutor="E02", aprendiz="N1", tarea="leche", minutos=20)])
    return cfg


@patch("sdsc.mundo.CALENTAMIENTO", 2)
class Practica(unittest.TestCase):
    def test_reemplazo(self):
        cfg = caso()
        r = simular(cfg)
        self.assertTrue(r["tutorias"][0]["realizada"])
        self.assertTrue(any(x["persona"] == "N1" for x in r["practica"]))
        for x in r["practica"]:
            self.assertFalse(x["persona"] == "E03" and x["fecha"] >= "2027-01-06")
            self.assertFalse(x["persona"] == "N1" and x["fecha"] < "2027-01-06")
        control = simular(dict(cfg, aprendizaje={}))
        self.assertEqual(control["gestion"][:2], r["gestion"][:2])
        sin = simular(dict(cfg, aprendizaje=dict(altas=cfg["aprendizaje"]["altas"])))
        self.assertEqual(sin["gestion"][2]["nomina"], r["gestion"][2]["nomina"])
        self.assertNotEqual(sin["practica"], r["practica"])
        self.assertTrue(all(v["entrega"] is not None for v in r["visitas"] if v["ticket"]))

    def test_practica(self):
        e = Equipo(caso())
        e.abrir("2027-01-06", [])
        self.assertFalse(e.sesiones[0]["realizada"])
        n = dict(persona="N1")
        inicial = e.factor(n,"leche")
        e.practicar("N1", "leche", 40)
        rapido = e.factor(n,"leche")
        self.assertLess(rapido, inicial)
        self.assertEqual(e.factor(n,"cobro"), inicial)
        e.abrir("2027-02-11", [])
        self.assertGreater(e.factor(n,"leche"), rapido)

    def test_privado(self):
        s = Sesion(caso(), ":memory:")
        self.addCleanup(s.db.close)
        for k in ("practica","tutorias","aprendizaje"):
            with self.assertRaises(ValueError):
                s.medir(k)
            self.assertNotIn(k,s.datos)

    def test_identidades(self):
        cfg = caso()
        cfg["aprendizaje"]["altas"][0]["persona"] = "E02"
        with self.assertRaises(ValueError):
            Equipo(cfg)
