import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import numpy as np

from sdsc import servicio
from sdsc.generar_servicio import construir
from sdsc.generar import escribir
from sdsc.registros import generar
from sdsc.mundo import simular

CASOS = Path(__file__).resolve().parents[1]/"casos"


def caso():
    c = json.loads((CASOS/"vivo-roma.json").read_text())
    c["fin"] = (date.fromisoformat(c["inicio"])+timedelta(days=6)).isoformat()
    return c


class Servicio(unittest.TestCase):
    def test_triangular_reproduce_cuantiles_y_media(self):
        p = servicio.parametros(servicio.variante({}, "caja_santa_fe"))
        a,m,b = servicio.SANTA_FE_S
        self.assertEqual(servicio.triangular(0,(a,m,b)),a)
        self.assertEqual(servicio.triangular(1,(a,m,b)),b)
        self.assertAlmostEqual(servicio.triangular((m-a)/(b-a),(a,m,b)),m)
        x = np.random.default_rng(80).lognormal(0,.28,20000)
        y = np.array([servicio.caja_base(p,v) for v in x])
        self.assertGreaterEqual(y.min(),a)
        self.assertLessEqual(y.max(),b)
        self.assertAlmostEqual(y.mean(),(a+m+b)/3,delta=1.0)
        self.assertTrue(np.all(np.diff(y[x.argsort()])>=0))

    def test_variabilidad_preserva_media(self):
        x = np.random.default_rng(80).lognormal(0,.28,100000)
        p = servicio.parametros({"servicio":{"sigma_barra":.55}})
        y = servicio.ruido_barra(p,x)
        self.assertAlmostEqual(x.mean(),y.mean(),delta=.01)
        self.assertGreater(y.std(),1.8*x.std())

    def test_parametros_invalidos(self):
        for p in (None, [], {"x":1}, {"caja_ley":"uniforme"},
                  {"caja_triangulo_s":[1,4,3]}, {"sigma_barra":float("nan")},
                  {"agrupar_iguales":1}, {"estacion_s":0},
                  {"factor_tarea":{"desconocida":1}},
                  {"factor_persona_tarea":{"E01":{"cobro":-1}}}):
            with self.assertRaises(ValueError):
                servicio.parametros({"servicio":p})

    def test_factores_separan_persona_y_tarea(self):
        p = servicio.parametros({"servicio":{"factor_tarea":{"leche":1.2},
          "factor_persona_tarea":{"E03":{"leche":.8,"espresso":1.25}}}})
        self.assertAlmostEqual(servicio.factor(p,"E03","leche"),.96)
        self.assertEqual(servicio.factor(p,"E03","espresso"),1.25)
        self.assertEqual(servicio.factor(p,"E04","leche"),1.2)
        self.assertEqual(servicio.factor(p,"E03","cobro"),1)

    @patch("sdsc.mundo.CALENTAMIENTO", 2)
    def test_referencia_y_traza_no_alteran_registros(self):
        c = caso()
        a, r = generar(c)
        b, s = generar(dict(c, servicio=servicio.parametros({}), traza_servicio=True))
        traza = s.pop("servicio_real")
        self.assertEqual(a,b)
        self.assertEqual(r,s)
        self.assertTrue(traza)
        self.assertTrue(all(t["fin_s"]>t["inicio_s"] for t in traza))
        self.assertEqual(set(t["tarea"] for t in traza if t["puesto"]=="caja") & {"cobro"},{"cobro"})
        with tempfile.TemporaryDirectory() as d:
            escribir(dict(c, traza_servicio=True),d)
            self.assertTrue((Path(d)/"verdad"/c["id"]/"servicio_real.csv").exists())
            self.assertFalse((Path(d)/"datos"/c["id"]/"servicio_real.csv").exists())

    @patch("sdsc.mundo.CALENTAMIENTO", 2)
    def test_sin_secuenciar_no_hay_lotes_dobles(self):
        c = caso()
        c["traza_servicio"] = True
        a = simular(c)["servicio_real"]
        b = simular(servicio.variante(c,"sin_secuenciar"))["servicio_real"]
        barra = lambda x:[t for t in x if t["tarea"] in ("espresso","leche","otras_bebidas","alimentos")]
        self.assertTrue(any(t["unidades"]==2 for t in barra(a)))
        self.assertTrue(all(t["unidades"]==1 for t in barra(b)))

    def test_configuraciones_cruzadas(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as d2:
            args = (CASOS, ["historico","caja_santa_fe"], 91)
            kw = dict(perfiles=["historico","retorno_debil"],llegadas_perfiles=["historico","grupos_portland"])
            m = construir(*args,d,**kw)
            self.assertEqual(m,construir(*args,d2,**kw))
            self.assertEqual(len(m),40)
            c = [json.loads((Path(d)/x["archivo"]).read_text()) for x in m if x["zona"]=="roma"]
            self.assertEqual(len({json.dumps(x["semillas"]) for x in c}),1)
            self.assertTrue(all(x["traza_servicio"] for x in c))


if __name__=="__main__":
    unittest.main()
