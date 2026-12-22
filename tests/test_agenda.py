import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from sdsc.contraste_barrio import escenario
from sdsc.prueba import Sesion, servidor


class Agenda(unittest.TestCase):
    def setUp(self):
        self.cfg = escenario("menos_paso")
        self.cfg["fin"] = "2027-01-10"
        patcher = patch("sdsc.mundo.CALENTAMIENTO", 3)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_corte(self):
        for k in ("menos_paso","menor_captacion","caja_lenta","app"):
            self.assertEqual(escenario(k)["cambios"][0]["desde"], "2027-04-05")

    def test_http(self):
        s = Sesion(self.cfg, ":memory:")
        self.addCleanup(s.db.close)
        clave = "a"*32
        http = servidor(s, clave, 0)
        self.addCleanup(http.server_close)
        Thread(target=http.serve_forever,daemon=True).start()
        self.addCleanup(http.shutdown)

        def pedir(ruta, cuerpo=None):
            req = Request("http://127.0.0.1:%s/" % http.server_port + ruta,
                          headers={"Authorization":"Bearer "+clave},
                          data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
            with urlopen(req,timeout=15) as f:
                return json.load(f)

        for k in ("banqueta","muestra"):
            self.assertEqual(s.datos[k],[])
            with self.assertRaises(HTTPError):
                pedir("datos/"+k)
            plan = dict(dias=2,desde=12,hasta=14)
            a = pedir("medir/"+k,plan)
            self.assertEqual(a,pedir("medir/"+k,plan))
            self.assertEqual(pedir("datos/"+k),[])
        self.assertEqual(a["saldo"],1)
        pedir("experimento",dict(dias=4,accion="observar",prediccion="afluencia estable"))
        for k in ("banqueta","muestra"):
            filas = pedir("datos/"+k)
            self.assertTrue(filas)
            self.assertTrue(all(x["fecha"] in ("2027-01-11","2027-01-12")
                                and "12:00"<=x["hora"]<"14:00" for x in filas))
        self.assertEqual(len(pedir("datos/banqueta")),16)

    def test_reiniciar(self):
        with TemporaryDirectory() as tmp:
            ruta = str(Path(tmp)/"agenda.db")
            s = Sesion(self.cfg,ruta)
            s.medir("terminal")
            self.assertTrue(s.leer("terminal"))
            s.medir("muestra",dict(dias=3,desde=8,hasta=10))
            paso = dict(dias=2,accion="observar",prediccion="estable")
            s.avanzar(paso)
            antes = s.leer("muestra")
            s.db.close()
            s = Sesion(self.cfg,ruta)
            try:
                self.assertEqual(s.leer("muestra"),antes)
                s.avanzar(paso)
                self.assertEqual(max(x["fecha"] for x in s.leer("muestra")),"2027-01-13")
                with self.assertRaises(ValueError):
                    s.medir("banqueta",dict(dias=1,desde=8,hasta=9))
            finally:
                s.db.close()

    def test_no_cobra_invalida(self):
        s = Sesion(self.cfg,":memory:")
        self.addCleanup(s.db.close)
        p = dict(dias=2,desde=8,hasta=10)
        for plan in (None,dict(p,dias=0),dict(p,hasta=8),dict(p,dias=True),
                     dict(p,inicio="2027-01-01"),dict(p,dias=29)):
            with self.assertRaises(ValueError):
                s.medir("muestra",plan)
        self.assertEqual(s.resumen()["saldo"],6)
        s.medir("muestra",p)
        with self.assertRaises(ValueError):
            s.medir("muestra",dict(p,hasta=12))
        self.assertEqual(s.resumen()["saldo"],3)
