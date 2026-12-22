import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError

import numpy as np

from sdsc.mecanismos import controles, recordar, NOMBRES
from sdsc.prueba import Sesion, servidor
from sdsc.mundo import simular

C = json.loads((Path(__file__).parents[1]/"casos/cdmx-01.json").read_text())
C["fin"] = "2027-01-06"
PETICION = dict(dias=2, accion="caja_rapida", prediccion="menos fila")


class Prueba(unittest.TestCase):
    def test_no_aprende_ni_transmite_cero(self):
        for espera, boca in [(True,True),(False,True),(True,False),(False,False)]:
            mem = np.array([10.,10.,10.,10.])
            recordar(mem, np.array([0,1]), np.array([0.,5.]), ["sin_mesa","compro"],
                     np.array([[2],[3]]), .2, dict(espera=espera,boca=boca))
            np.testing.assert_allclose(mem,[10,8.5 if espera else 10,10,9 if boca else 10])

    @patch("sdsc.mundo.CALENTAMIENTO", 2)
    def test_congelar(self):
        with self.assertRaises(ValueError):
            controles(dict(mecanismos={"habito":1}))
        with self.assertRaises(ValueError):
            controles(dict(mecanismos={"hábito":False}))
        r = simular(dict(C,mecanismos=dict.fromkeys(NOMBRES,False)))
        for k in ("habito_medio","espera_recordada_min"):
            self.assertEqual(len({x[k] for x in r["dias"]}),1)
        self.assertFalse(any(x["refuerzo"] for x in r["gestion"]))

    @patch("sdsc.mundo.CALENTAMIENTO", 2)
    def test_secuencia_y_reinicio(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"estado.sqlite"
            s = Sesion(C, db, cupo=1)
            pasado = s.leer("pos")
            for tabla in ("costos","conteo","turnos","verdad","sensor","casos"):
                with self.assertRaises(ValueError):
                    s.leer(tabla)
            self.assertNotIn("cajero_id",pasado[0])
            for tabla in ("costos","conteo","turnos"):
                with self.assertRaises(ValueError):
                    s.medir(tabla)
            self.assertEqual(s.medir("salon")["saldo"],2)
            self.assertEqual(s.medir("salon")["saldo"],2)
            s.medir("sensor")
            with self.assertRaises(ValueError):
                s.medir("contexto")
            for datos in (dict(desde="2026-01-01"),dict(dias=29),dict(prediccion=""),dict(semilla=1)):
                with self.assertRaises(ValueError):
                    s.avanzar(PETICION|datos)
            s.avanzar(PETICION)
            self.assertEqual(len(s.estado["cfg"]["innovaciones"]),2)
            self.assertEqual(s.leer("pos")[:len(pasado)], pasado)
            final = s.leer("pos")
            s.db.close()
            t = Sesion(C,db)
            self.assertEqual(t.leer("pos"),final)
            self.assertEqual(t.resumen()["saldo"],0)
            with self.assertRaises(ValueError):
                t.avanzar(PETICION)
            t.db.close()

    @patch("sdsc.mundo.CALENTAMIENTO", 1)
    def test_http(self):
        s = Sesion(dict(C,perfil="cdmx-v1"),":memory:")
        token = "x"*40
        with servidor(s,token,0) as http:
            threading.Thread(target=http.serve_forever,daemon=True).start()
            try:
                url = "http://127.0.0.1:%d" % http.server_port
                h = {"Authorization":"Bearer "+token}
                with self.assertRaises(HTTPError) as error:
                    urlopen(url+"/estado")
                self.assertEqual(error.exception.code,401)
                for ruta in ("/casos","/datos/costos","/datos/pos?caso=otro","/datos/conteo"):
                    with self.assertRaises(HTTPError):
                        urlopen(Request(url+ruta,headers=h))
                with urlopen(Request(url+"/estado",headers=h)) as r:
                    self.assertEqual(json.load(r)["autorizadas"],["pos"])
                for _ in range(2):
                    with urlopen(Request(url+"/medir/salon",headers=h,method="POST")) as r:
                        self.assertEqual(json.load(r)["saldo"],2)
                    with urlopen(Request(url+"/datos/salon",headers=h)) as r:
                        fotos = json.load(r)
                    self.assertTrue(fotos)
                    self.assertTrue(all(type(x["limpieza"]) is int for x in fotos))
                    self.assertEqual(fotos,s.leer("salon"))
            finally:
                http.shutdown()
                s.db.close()

    def test_medicion_invalida_no_cobra(self):
        datos = {"salon":[dict(fecha="2027-01-04", hora="07:00", mesas=7,
                             plazas=18, ocupadas=1, sentados=1, limpieza=np.int64(2))]}
        s = Sesion(C,":memory:",motor=lambda _: (datos,None))
        with self.assertRaises(TypeError):
            s.medir("salon")
        self.assertEqual(s.resumen()["saldo"],6)
        self.assertEqual(s.resumen()["autorizadas"],["pos"])
        self.assertEqual(s.estado["eventos"],[])
        s.db.close()
