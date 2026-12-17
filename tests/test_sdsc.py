import json
import shutil
import tempfile
import threading
import unittest
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sdsc.api import servidor
from sdsc.mundo import CambioInvalido
from sdsc.registros import generar

RAIZ = Path(__file__).parent.parent
CFG = json.loads((RAIZ / "casos" / "caso-01.json").read_text(encoding="utf-8"))
CORTO = {**CFG, "cambios": [], "fin": "2027-02-28"}


def con(*cambios):
    return generar({**CORTO, "cambios": list(cambios)})


class Mundo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T, cls.R = con()

    def test_mismo_mundo_con_la_misma_semilla(self):
        self.assertEqual(self.T, con()[0])

    def test_toda_visita_tiene_un_desenlace_y_todo_lo_pagado_se_entrega(self):
        for v in self.R["visitas"]:
            self.assertIn(v["resultado"], {"compro", "no_se_formo", "abandono", "sin_producto"})
            if v["resultado"] == "compro":
                self.assertLessEqual(v["llega"], v["atiende"])
                self.assertLessEqual(v["atiende"], v["paga"])
                self.assertLessEqual(v["paga"], v["entrega"])

    def test_el_inventario_cuadra_dia_con_dia(self):
        previo = {}
        for f, k, ini, entra, usa, merma, fin in self.R["inventario"]:
            self.assertAlmostEqual(ini + entra - usa - merma, fin, places=4)
            self.assertGreaterEqual(fin, -1e-9)
            if k in previo:
                self.assertAlmostEqual(previo[k], ini)
            previo[k] = fin

    def test_el_pos_no_muestra_a_quien_se_fue(self):
        res = Counter(v["resultado"] for v in self.R["visitas"])
        tickets = {x["ticket_id"] for x in self.T["pos"]}
        self.assertGreater(len(self.R["visitas"]), res["compro"])
        self.assertLessEqual(len(tickets), res["compro"])

    def test_un_cambio_no_altera_el_pasado(self):
        for c in ({"tipo": "plantilla", "desde": "2027-02-01", "quitar": ["E03"]}, {"tipo": "precio", "desde": "2027-02-01", "factor": 1.2}):
            T = con(c)[0]
            for k in T:
                a, b = ([x for x in t[k] if x["fecha"] < "2027-02-01"] for t in (self.T, T))
                self.assertEqual(a, b)
            self.assertNotEqual(self.T["pos"], T["pos"])

    def test_los_efectos_van_en_la_direccion_esperada(self):
        def compras(R):
            return sum(v["resultado"] == "compro" for v in R["visitas"])

        def espera(R):
            e = [v["espera_min"] for v in R["visitas"] if v["dia"] >= "2027-01-10" and v["llega"] < 11 * 3600]
            return sum(e) / len(e)
        d = "2027-01-10"
        self.assertLess(compras(con({"tipo": "precio", "desde": d, "factor": 1.3})[1]), compras(self.R))
        self.assertLess(compras(con({"tipo": "competencia", "desde": d, "fuerza": 1.0})[1]), compras(self.R))
        self.assertGreater(espera(con({"tipo": "plantilla", "desde": d, "quitar": ["E03"]})[1]), espera(self.R))

    def test_perder_registros_no_cambia_el_mundo(self):
        T, R = con({"tipo": "registro", "desde": "2027-02-01", "fraccion_perdida": 0.3})
        self.assertEqual([v["ticket"] for v in R["visitas"]], [v["ticket"] for v in self.R["visitas"]])
        self.assertLess(len(T["pos"]), len(self.T["pos"]))
        self.assertEqual(T["comandas"], self.T["comandas"])

    def test_un_refuerzo_no_cambia_a_los_demas(self):
        d = "2027-01-10"
        base = [x for x in self.R["turnos"]]
        self.assertTrue(any(x[1] == "suplente" for x in base))
        for ini, fin in ((8, 10), (7, 13)):
            R = con({"tipo": "plantilla", "desde": d, "agregar": [{"persona": "E08", "puesto": "caja", "inicio": ini, "fin": fin}]})[1]
            # la hora exacta de salida depende de si queda trabajo; persona, puesto y entrada no
            self.assertEqual([x[:4] for x in base], [x[:4] for x in R["turnos"] if x[1] != "E08"])

    def test_turnos_imposibles(self):
        for t in ({"persona": "E01", "puesto": "caja", "inicio": 8, "fin": 10}, {"persona": "E08", "puesto": "caja", "inicio": 10, "fin": 8}):
            with self.assertRaises(CambioInvalido):
                con({"tipo": "plantilla", "desde": "2027-01-10", "agregar": [t]})

    def test_el_folio_de_comanda_sigue_la_emision(self):
        c = self.T["comandas"]
        self.assertEqual(c, sorted(c, key=lambda x: (x["fecha"], x["hora_emision"])))
        self.assertEqual([x["comanda_id"] for x in c], sorted(x["comanda_id"] for x in c))

    def test_sin_personal_en_barra_termina(self):
        with self.assertRaises((TypeError, ValueError)):
            con({"tipo": "plantilla", "desde": "2027-01-10", "quitar": ["E02", "E03", "E05"]})


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        for x in ("datos", "casos"):
            shutil.copytree(RAIZ / x, Path(cls.dir, x))
        cls.s = servidor(0, cls.dir)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.s.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()
        shutil.rmtree(cls.dir)

    def get(self, ruta):
        with urlopen(self.url + ruta) as r:
            return json.load(r)

    def post(self, cuerpo):
        with urlopen(Request(self.url + "/experimentos", json.dumps(cuerpo).encode(), method="POST")) as r:
            return json.load(r)

    def falla(self, codigo, f, *a):
        with self.assertRaises(HTTPError) as e:
            f(*a)
        self.assertEqual(e.exception.code, codigo)
        e.exception.close()

    def test_primeros_diez_dias_de_un_insumo(self):
        r = self.get("/datos/caso-01/inventario?insumo=leche&desde=2027-03-01&hasta=2027-03-10")
        self.assertTrue(r["filas"])
        self.assertEqual({x["insumo"] for x in r["filas"]}, {"leche"})
        self.assertTrue(all("2027-03-01" <= x["fecha"] <= "2027-03-10" for x in r["filas"]))

    def test_paginas(self):
        q = "/datos/caso-01/pos?desde=2027-03-01&hasta=2027-03-02"
        todo = self.get(q)
        partes = [self.get(f"{q}&limite=100&salto={i}")["filas"] for i in range(0, todo["total"], 100)]
        self.assertEqual(sum(partes, []), todo["filas"])

    def test_errores(self):
        for c, r in ((404, "/datos/otro/pos"), (404, "/datos/caso-01/verdad"), (400, "/datos/caso-01/pos?x=1"),
                     (400, "/datos/caso-01/pos?desde=ayer"), (400, "/datos/caso-01/pos?limite=0"), (404, "/datos/caso-01/pos?experimento=abc")):
            self.falla(c, self.get, r)
        self.falla(400, self.post, {"caso": "caso-01", "hasta": "2027-07-10", "cambio": {"tipo": "competencia", "desde": "2027-07-05"}})
        self.falla(400, self.post, {"caso": "caso-01", "hasta": "2027-07-10", "cambio": {"tipo": "plantilla", "desde": "2027-07-05", "agregar": 3}})

    def test_experimento(self):
        e = self.post({"caso": "caso-01", "hasta": "2027-07-18", "prediccion": "bajan los tickets",
                       "cambio": {"tipo": "precio", "desde": "2027-07-05", "factor": 1.3}})
        control = self.post({"caso": "caso-01", "hasta": "2027-07-18"})
        def tickets(x):
            return len({f["ticket_id"] for f in self.get(f"/datos/caso-01/pos?desde=2027-07-05&experimento={x['id']}")["filas"]})
        self.assertLess(tickets(e), tickets(control))
        pasado = "/datos/caso-01/turnos?hasta=2027-07-04"
        self.assertEqual(self.get(pasado)["filas"], self.get(f"{pasado}&experimento={e['id']}")["filas"])
        pasado = "/datos/caso-01/pos?hasta=2027-01-20"
        self.assertEqual(self.get(pasado)["filas"], self.get(f"{pasado}&experimento={e['id']}")["filas"])
        self.assertEqual(json.loads(Path(self.dir, "experimentos", f"{e['id']}.json").read_text(encoding="utf-8"))["prediccion"], "bajan los tickets")


if __name__ == "__main__":
    unittest.main()
