import json
import tempfile
import unittest
from pathlib import Path
from datetime import date, timedelta

import numpy as np

from sdsc.clientela import ESPEC, ESCENARIOS, parametros, variante
from sdsc.generar_clientela import construir
from sdsc.mecanismos import recordar
from sdsc.mundo import poblacion, simular
from sdsc.variacion import mudar

CASOS = Path(__file__).resolve().parents[1] / "casos"

def caso():
    c = json.loads((CASOS / "vivo-hospital.json").read_text(encoding="utf-8"))
    c["fin"] = (date.fromisoformat(c["inicio"]) + timedelta(days=2)).isoformat()
    return c

class Clientela(unittest.TestCase):
    def test_validacion_y_composicion(self):
        for e in ESCENARIOS:
            parametros(variante({}, e))
        for malo in (None, [], {"inventado": 1}, {"paciencia_mediana_min": 0},
                     {"actualiza_memoria": float("nan")}, {"peso_espera": True},
                     {"olvido_habito_diario": .5}):
            with self.assertRaises(ValueError):
                parametros({"clientela": malo})
        with self.assertRaises(ValueError):
            variante({}, "paciencia_corta", "paciencia_larga")
        self.assertEqual(variante({}, "paciencia_corta", "retorno_debil")["clientela"]["peso_espera"], .55)

    def test_paciencia_distribuida_y_mismo_azar(self):
        c = caso()
        a, b = poblacion(variante(c, "paciencia_corta")), poblacion(variante(c, "paciencia_larga"))
        np.testing.assert_allclose(b["paciencia"], a["paciencia"] * 3)
        self.assertGreater(np.std(a["paciencia"]), 0)
        for k in a.keys() - {"paciencia"}:
            np.testing.assert_array_equal(a[k], b[k])

    def test_memoria_y_mudanza(self):
        m = np.array([2., 2., 2.])
        recordar(m, np.array([0, 1]), np.array([10., 10.]), ["compro", "sin_mesa"],
                 np.zeros((3, 1), dtype=int), 0., {"espera": True, "boca": False}, actualiza=.5)
        np.testing.assert_allclose(m, [6., 2., 2.])
        c = caso()
        a = poblacion(c)
        b = poblacion(dict(c, clientela={"memoria_inicial_min": 7.}))
        a["id"] = np.arange(len(a["habito"]))
        mudar(a, b, np.array([0]), 1, len(a["habito"]))
        self.assertEqual(a["memoria"][0], 7.)

    def test_historico_y_perfil_explicito(self):
        c = caso()
        a, b = simular(c), simular(dict(c, clientela=parametros({})))
        # Los NaN de agregados vacíos no son iguales por definición.
        self.assertEqual(json.dumps(a, sort_keys=True, default=str), json.dumps(b, sort_keys=True, default=str))

    def test_sin_retorno_preserva_llegadas_ante_demora(self):
        c = variante(caso(), "sin_retorno_operativo")
        # La operación sí cambia, pero no puede modificar el deseo futuro de venir.
        otro = dict(c, cambios=c["cambios"] + [{"tipo": "local", "desde": c["inicio"], "demora_caja": 3*c["local"]["demora_caja"]}])
        a, b = simular(c), simular(otro)
        llegadas = lambda r: [(v["dia"], v["persona"], v["llega"]) for v in r["visitas"]]
        self.assertEqual(llegadas(a), llegadas(b))
        self.assertTrue(all(v["resultado"] for v in b["visitas"]))

    def test_manifest_reproducible(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            e = ["historico", "paciencia_larga"]
            m = construir(CASOS, e, 99, a)
            self.assertEqual(m, construir(CASOS, e, 99, b))
            self.assertEqual(len(m), 10)
            aa, bb = [json.loads((Path(a)/f"clientela-reforma-{e}.json").read_text())
                      for e in ("historico", "paciencia-larga")]
            self.assertEqual(aa["semilla"], bb["semilla"])
            self.assertEqual(aa.get("semillas"), bb.get("semillas"))
            self.assertNotEqual(aa["id"], bb["id"])

if __name__ == "__main__":
    unittest.main()
