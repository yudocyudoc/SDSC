import json
import tempfile
import unittest
from pathlib import Path
from datetime import date, timedelta

import numpy as np

from sdsc import llegadas
from sdsc.generar_llegadas import construir
from sdsc.local import Local
from sdsc.mundo import poblacion, simular

CASOS = Path(__file__).resolve().parents[1] / "casos"


def caso():
    c = json.loads((CASOS / "vivo-hospital.json").read_text(encoding="utf-8"))
    c["fin"] = (date.fromisoformat(c["inicio"]) + timedelta(days=6)).isoformat()
    return c


class Llegadas(unittest.TestCase):
    def test_portland_reproduce_categorias_publicadas(self):
        p = llegadas.parametros(llegadas.variante({}, "grupos_portland"))
        for tipo, dow in (("laborable", 4), ("fin_semana", 5)):
            x = llegadas.grupos(p, dow)
            n = np.array(llegadas.PORTLAND[tipo])
            np.testing.assert_allclose([x[0], x[1], sum(x[2:])], n / n.sum())
        self.assertGreater(llegadas.grupos(p, 5)[1], llegadas.grupos(p, 4)[1])

    def test_parametros_invalidos(self):
        for v in (None, [], {"no_existe": 1}, {"grupos_laborable": [1, 0, 0]},
                  {"grupos_fin_semana": [1, 0, 0, -1]}, {"grupos_fin_semana": [1, 1, 0, 0]},
                  {"hora_visita_sigma_h": -1}, {"ganas_sigma_logit": True},
                  {"rafagas_conservar_horario": 1}):
            with self.assertRaises(ValueError):
                llegadas.parametros({"llegadas": v})

    def test_grupos_no_alteran_otros_sorteos_locales(self):
        p = caso()["local"]
        n = 10000
        a = Local(p, np.random.default_rng(42), n, np.zeros(n), 72000)
        b = Local(p, np.random.default_rng(42), n, np.zeros(n), 72000,
                  grupos=llegadas.reparto_portland("laborable"))
        np.testing.assert_array_equal(a.azar, b.azar)
        np.testing.assert_array_equal(a.duracion, b.duracion)
        self.assertAlmostEqual((b.grupos == 1).mean(), 578/671, delta=.015)

    def test_perfil_historico_identico(self):
        c = caso()
        a = simular(c)
        b = simular(dict(c, llegadas=llegadas.parametros({})))
        self.assertEqual(json.dumps(a, default=str, sort_keys=True), json.dumps(b, default=str, sort_keys=True))

    def test_perfil_no_reemplaza_poblacion(self):
        c = caso()
        a = poblacion(c)
        b = poblacion(llegadas.variante(c, "grupos_portland"))
        for k in a:
            np.testing.assert_array_equal(a[k], b[k])

    def test_preserva_elegibilidad_al_desplazar(self):
        a = np.array([9., 10., 15., 19.999, 20., 30.]) * 3600
        b = np.array([11., 9., 18., 21., 18., 31.]) * 3600
        z = llegadas.limitar_rafagas(a, b, 36000, 72000)
        np.testing.assert_array_equal(z, np.array([9., 10., 18., 21., 20., 31.]) * 3600)

    def test_manifiesto_cruzado(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            m = construir(CASOS, ["historico", "grupos_portland"], 99, a,
                          ["historico", "retorno_debil"])
            self.assertEqual(m, construir(CASOS, ["historico", "grupos_portland"], 99, b,
                                          ["historico", "retorno_debil"]))
            self.assertEqual(len(m), 20)
            mundos = [json.loads((Path(a)/x["archivo"]).read_text()) for x in m if x["zona"] == "roma"]
            self.assertEqual(len({c["semilla"] for c in mundos}), 1)
            self.assertEqual(len({json.dumps(c["semillas"]) for c in mundos}), 1)
            self.assertEqual(len({c["id"] for c in mundos}), 4)


if __name__ == "__main__":
    unittest.main()
