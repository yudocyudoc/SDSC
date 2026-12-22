import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import numpy as np

from sdsc import mexico
from sdsc.local import validar
from sdsc.registros import generar

RAIZ = Path(__file__).parents[1]


class Mexico(unittest.TestCase):
    def test_normales(self):
        rng = np.random.default_rng(812)
        for mes, (maxima, mm, dias) in enumerate(mexico.TACUBAYA, 1):
            fecha = date(2028, mes, 1)
            n = mexico.monthrange(2028, mes)[1]
            datos = np.array([mexico.clima(rng, fecha) for _ in range(20000)])
            self.assertAlmostEqual(datos[:,1].mean(), maxima, delta=.07)
            self.assertAlmostEqual((datos[:,0]>=1).mean()*n, dias, delta=.40)
            self.assertAlmostEqual(datos[:,0].mean()*n, mm, delta=max(1.2, mm*.06))

    def test_estancias(self):
        m = mexico.permanencias(np.random.default_rng(22),100000)
        conteos = np.histogram(m, [0,12,20,45,100,180,241])[0]
        np.testing.assert_allclose(conteos/len(m), mexico.PESOS, atol=.005)

    @patch("sdsc.mundo.CALENTAMIENTO", 3)
    def test_perfil_y_delivery(self):
        a, b = [json.loads((RAIZ / f"casos/cdmx-0{i}.json").read_text()) for i in (1,2)]
        self.assertEqual(a["local"], b["local"])
        self.assertEqual(a["local"]["salario_hora"], round(10082/208*1.30,2))
        a["fin"] = b["fin"] = "2027-01-10"
        b["cambios"][0]["desde"] = "2027-01-07"
        t, r = generar(a)
        u, s = generar(b)
        self.assertEqual(t["contexto"], u["contexto"])
        self.assertEqual(r["gestion"][:3],s["gestion"][:3])
        self.assertGreater(len(u["envios"]),0)
        for x in s["gestion"]:
            n = sum(env[0]==x["fecha"] for env in s["envios"])
            self.assertAlmostEqual(x["gastos_app"], .30*x["ventas_app"] + n*6)
        precios = {x["articulo"]:x["precio"] for x in t["precios"]}
        for k,v in mexico.CARTA.items():
            self.assertEqual(precios[k],v)
        with self.assertRaises(ValueError):
            validar(dict(a["local"],marketing=.99))
        with self.assertRaises(ValueError):
            generar(dict(a,perfil="cdmx-typo"))
