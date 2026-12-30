import copy
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from sdsc import urbano
from sdsc.api import Almacen
from sdsc.generar import escribir
from sdsc.mundo import simular, poblacion, CALENTAMIENTO
from sdsc.plantillas_urbanas import comparar_config

RAIZ=Path(__file__).resolve().parents[1]

def caso(zona="reforma"):
    return json.loads((RAIZ/f"casos/urbano-{zona}.json").read_text(encoding="utf-8"))

class Urbano(unittest.TestCase):
    def test_contextos_y_horizonte(self):
        for zona in urbano.PERFILES:
            c=caso(zona); datos=urbano.validar(c,CALENTAMIENTO)
            self.assertEqual(len(datos),884)
            self.assertEqual(urbano.publico(c)["cp"], c["urbano"]["cp"])
            self.assertTrue(all(x[0]>=0 for x in datos.values()))
        c=caso(); c["fin"]="2026-01-01"
        with self.assertRaises(ValueError):
            urbano.validar(c,CALENTAMIENTO)

    def test_poblaciones_realmente_distintas(self):
        a=poblacion(caso()); b=poblacion(caso("universitaria"))
        self.assertGreater(np.mean(a["tipo"]==0),.60)
        self.assertGreater(np.mean(b["tipo"]==2),.5)
        self.assertLess(np.median(a["paciencia"]),np.median(b["paciencia"]))

    def test_clima_y_registro_no_filtran_verdad(self):
        c=caso(); c["fin"]="2024-01-04"; c["personas"]=600
        with tempfile.TemporaryDirectory() as tmp:
            escribir(c,tmp)
            a=Almacen(tmp)
            filas=a.consultar(c["id"],"contexto",{})["filas"]
            self.assertEqual(len(filas),4)
            for f in filas:
                self.assertEqual((f["lluvia_mm"],f["temp_max"]),urbano.clima(c["urbano"],date.fromisoformat(f["fecha"])))
            datos=a.ubicacion(c["id"])
            for secreto in ("mezcla","paciencia","cambios","semilla","salarios"):
                self.assertNotIn(secreto,datos)
            self.assertTrue(datos["cafeteria_ficticia"])

    def test_contraste_nominal_y_prefijo(self):
        c=caso()
        a,b=comparar_config(c)
        turno=[x for x in c["turnos"] if x["persona"] in ("E02","E03")]
        nuevo=b["cambios"][-1]["agregar"]
        self.assertEqual([sum(x["inicio"]<=h<x["fin"] for x in turno) for h in range(24)],
                         [sum(x["inicio"]<=h<x["fin"] for x in nuevo) for h in range(24)])
        # La misma intervención, adelantada en una prueba pequeña.
        a["fin"]=b["fin"]="2024-01-06";a["personas"]=b["personas"]=600
        b["cambios"][-1]["desde"]="2024-01-04"
        r,s=simular(a),simular(b)
        self.assertEqual(r["dias"][:3],s["dias"][:3])
        self.assertEqual(r["gestion"][:3],s["gestion"][:3])
        self.assertNotEqual(r["gestion"][3:],s["gestion"][3:])

    def test_reproducibilidad_y_balances(self):
        c=caso("hospital");c["personas"]=800;c["fin"]="2024-01-04"
        r=simular(c);self.assertEqual(r,simular(c))
        for f,k,i,e,co,m,z in r["inventario"]:
            self.assertAlmostEqual(i+e-co-m,z,places=6)
        self.assertTrue(all(v["resultado"] and v["espera_min"] is not None for v in r["visitas"]))
        self.assertEqual(len({(v["dia"],v["persona"]) for v in r["visitas"]}),len(r["visitas"]))
