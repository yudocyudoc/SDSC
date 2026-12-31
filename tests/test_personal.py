import json
import unittest
from pathlib import Path
from unittest.mock import patch
from threading import Thread
from urllib.request import Request, urlopen

from sdsc.prueba import Sesion, servidor
from sdsc.registros import generar
from sdsc import personal

DIA = "2027-01-11"


def pedido(accion="contratar", **cambios):
    plan = dict(fechas=[DIA], inicio=8, fin=12, puesto="caja")
    plan.update(cambios)
    return dict(dias=2, accion=accion, plan=plan, prediccion="Se reduce la fila")


class Personal(unittest.TestCase):
    def setUp(self):
        p = patch("sdsc.mundo.CALENTAMIENTO", 2)
        p.start()
        self.addCleanup(p.stop)
        cfg = json.loads(Path("casos/barrio-pagos.json").read_text())
        cfg["fin"] = "2027-01-10"
        self.s = Sesion(cfg, ":memory:")
        self.addCleanup(self.s.db.close)

    def test_http(self):
        s = self.s
        http = servidor(s, "x"*32, 0)
        self.addCleanup(http.server_close)
        Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.shutdown)
        def enviar(ruta, pedido=None):
            data = None if pedido is None else json.dumps(pedido).encode()
            req = Request(f"http://127.0.0.1:{http.server_port}/"+ruta, data,
                          {"Authorization":"Bearer "+"x"*32})
            with urlopen(req) as r:
                return json.load(r)
        self.assertNotIn("persona", json.dumps(enviar("estado")["personal"]["turnos"]))
        enviar("medir/observacion", dict(dias=2, desde=8, hasta=10))
        self.assertEqual(enviar("datos/observacion"), [])
        self.assertEqual(enviar("experimento", pedido())["cupo"], 1)
        filas = enviar("datos/observacion")
        self.assertEqual(len(filas), 48)
        self.assertGreater(s.resumen()["personal"]["nomina_extra"][0]["mxn"], 0)
        self.assertEqual(set(filas[0]), {"fecha","hora","formados","articulos_pendientes","salidas"})
        cfg = s.estado["cfg"]
        _, r = generar(cfg)
        _, control = generar(dict(cfg, cambios=cfg["cambios"][:-1]))
        self.assertGreater(r["gestion"][-2]["nomina"], control["gestion"][-2]["nomina"])
        self.assertEqual([f for f,p,*_ in r["turnos"] if p=="__extra__"], [DIA])
        self.assertEqual(r["gestion"][:-2], control["gestion"][:-2])

    def test_seleccion(self):
        self.s.medir("observacion", dict(dias=2, desde=9, hasta=10, fechas=[DIA]))
        self.s.avanzar(dict(dias=2, accion="observar", prediccion="sin cambio"))
        self.assertEqual([x["fecha"] for x in self.s.leer("observacion")], [DIA]*12)

    @patch("sdsc.prueba.secrets.randbits", return_value=0)
    def test_movimientos(self, _innovaciones):
        # La prueba examina el movimiento, no una ausencia/retraso aleatorio.
        for p in (pedido("reasignar", codigo="T2"), pedido("mover_turno", codigo="T2",
                  inicio=12, fin=18, fechas=["2027-01-13"], puesto="barra")):
            self.s.avanzar(p)
        r = generar(self.s.estado["cfg"])[1]
        self.assertTrue(any(f==DIA and p=="E03" and puesto=="caja" and b-a==14400
                            for f,p,puesto,a,b in r["turnos"]))
        self.assertTrue(any(f=="2027-01-13" and p=="E03" and a>=12*3600
                            for f,p,_,a,_ in r["turnos"]))
        self.assertEqual(self.s.resumen()["cupo"], 0)

    def test_rechazo_atomico(self):
        antes = self.s.resumen()
        for p in [pedido(fechas=["2027-01-10"]), pedido(fechas=[DIA,DIA]), pedido(ritmo=1),
                  pedido(fechas=[]), pedido(inicio=True), pedido(puesto="otro"),
                  pedido("reasignar", codigo="T0", puesto="barra"),
                  pedido("mover_turno", codigo="T2"), pedido("reasignar", codigo="T6")]:
            with self.assertRaises(ValueError):
                self.s.avanzar(p)
            self.assertEqual(antes, self.s.resumen())

    def test_aprendizaje(self):
        cfg = self.s.estado["cfg"]
        cfg["fin"] = "2027-01-13"
        dias = [DIA, "2027-01-13"]
        personal.aplicar(cfg, "contratar", pedido(fechas=dias)["plan"], dias)
        ritmos = []
        class Traza:
            def abrir(self, f, turnos):
                ritmos.extend(t["ritmo"] for t in turnos if t["persona"]=="__extra__")
            def cerrar(self, *args):
                pass
        from sdsc.mundo import simular
        simular(cfg, entorno=Traza())
        self.assertEqual(len(ritmos), 2)
        self.assertGreater(ritmos[0], ritmos[1])
