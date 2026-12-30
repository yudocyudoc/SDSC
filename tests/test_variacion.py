import json
import unittest
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from sdsc import variacion
from sdsc.mundo import azar, poblacion, simular, turnos_del_dia, CambioInvalido

CASOS = Path(__file__).resolve().parents[1] / "casos"


def caso(nombre, fin="2024-02-11", **k):
    c = json.loads((CASOS / f"{nombre}.json").read_text(encoding="utf-8"))
    return dict(c, fin=fin, **k)


class Variacion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = simular(caso("vivo-reforma"))

    def test_sin_mecanismos_no_cambia_nada(self):
        a, b = simular(caso("rico-hospital", "2024-01-07")), simular(caso("rico-hospital", "2024-01-07", variacion={}, semillas={}))
        for v in a["visitas"] + b["visitas"]:
            v.pop("cliente", None)
        self.assertEqual(a["visitas"], b["visitas"])
        self.assertEqual(a["inventario"], b["inventario"])

    def test_balances(self):
        for _, k, ini, entra, usa, merma, fin in self.r["inventario"]:
            self.assertAlmostEqual(ini + entra - usa - merma, fin, 4, k)
        for x in self.r["operacion"]:
            self.assertEqual(x["tazas_preparadas"], x["tazas_vendidas"] + x["tazas_merma"])
        self.assertTrue(all(v["resultado"] and v["espera_min"] is not None for v in self.r["visitas"]))

    def test_nadie_trabaja_siete_dias_seguidos(self):
        dias = defaultdict(set)
        for f, p, *_ in self.r["turnos"]:
            dias[p].add(date.fromisoformat(f).toordinal())
        for p, d in dias.items():
            if p != "suplente":
                self.assertFalse(any(all(x + k in d for k in range(7)) for x in d), p)

    def test_pausa_nunca_excede_lo_debido(self):
        m = [x["minutos"] for x in self.r["incidentes"] if x["que"].startswith("pausa")]
        self.assertTrue(m and all(0 <= x <= 30.01 for x in m))

    def test_capas_independientes(self):
        c = caso("vivo-reforma")
        otra = variacion.Semillas(c["semilla"], {"equipo": 7})
        igual = variacion.Semillas(c["semilla"], {})
        self.assertEqual(azar(otra, 5, 2).random(), azar(igual, 5, 2).random())
        self.assertNotEqual(azar(otra, 5, 84).random(), azar(igual, 5, 84).random())
        np.testing.assert_array_equal(poblacion(dict(c, semilla=otra))["ganas"], poblacion(dict(c, semilla=igual))["ganas"])
        with self.assertRaises(ValueError):
            variacion.Semillas(1, {"suerte": 2})

    def test_quitar_titular_quita_relevo_y_respeta_fecha(self):
        c = caso("vivo-reforma")
        f = date(2024, 1, 3)  # descanso de E05, cubierto por R05
        base = turnos_del_dia(c, f, 2)
        self.assertIn("R05", {t["persona"] for t in base})
        cambio = dict(tipo="plantilla", desde=f.isoformat(), quitar=["E05"])
        otro = dict(c, cambios=c["cambios"] + [cambio])
        for d in range(-2, 7):
            fecha = f + timedelta(days=d)
            actual = turnos_del_dia(otro, fecha, d + 2)
            if d < 0:
                self.assertEqual(actual, turnos_del_dia(c, fecha, d + 2))
            else:
                self.assertFalse({"E05", "R05"} & {t["persona"] for t in actual})

    def test_no_inventa_entregas_si_se_quita_cobertura(self):
        c = caso("vivo-reforma", "2024-01-14")
        c["cambios"].append(dict(tipo="plantilla", desde="2024-01-08", quitar=["E05"]))
        with self.assertRaisesRegex(CambioInvalido, "visitas sin desenlace"):
            simular(c)

    def test_mudanza_no_hereda_compras(self):
        c = caso("vivo-reforma", personas=8)
        p, nuevos = poblacion(c), poblacion(dict(c, semilla=c["semilla"] + 1))
        p["id"] = np.arange(8)
        historial = [np.ones(8, dtype=bool) for _ in range(28)]
        quien = np.array([1, 4, 6])
        variacion.mudar(p, nuevos, quien, 1, 8, historial)
        self.assertEqual(np.sum(historial, axis=0).tolist(), [28, 0, 28, 28, 0, 28, 0, 28])
        self.assertEqual(p["id"].tolist(), [0, 9, 2, 3, 12, 5, 14, 7])
        self.assertTrue(np.all(p["habito"][quien] == 0))
        self.assertTrue(np.all(p["memoria"][quien] == 3.5))

    def test_efecto_del_dia_tiene_memoria(self):
        a, x = variacion.Dias({"dia": {"sigma": .15, "memoria": .7}}), []
        for d in range(4000):
            a.efecto(azar, 1, d, date(2024, 1, 2), np.zeros(1), 0, 1)
            x.append(a.x)
        self.assertAlmostEqual(np.corrcoef(x[:-1], x[1:])[0, 1], .7, delta=.05)
        self.assertAlmostEqual(np.std(x), 1, delta=.1)

    def test_rechaza_parametros_imposibles(self):
        for v in ({"humor": {}}, {"rehacer": {"prob": 2}}, {"dia": {"sigma": .1}}, {"fechas": {"02-14": 0}}):
            with self.assertRaises(ValueError):
                variacion.validar(v)


if __name__ == "__main__":
    unittest.main()
