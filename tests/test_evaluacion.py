import json
from pathlib import Path
from unittest.mock import patch
import unittest
from sdsc.evaluar_personal import calificar, sesiones_comparables, REPETICIONES
from sdsc.prueba import Sesion


def serie(valor, espera=1, ruido=0):
    return [dict(margen=valor+(-1)**i*ruido,espera=espera) for i in range(REPETICIONES)]


class Evaluacion(unittest.TestCase):
    def setUp(self):
        self.c = json.loads(Path("casos/barrio-pagos.json").read_text())
        self.c.update(fin="2027-01-10", interfaz_personal=2, ensayo="contratacion_v2",
                      negocio_declarado=dict(horas_minimas_turno=4, costo_turno=300,
                      dias_en_juego=78,inicio_pico=8,fin_pico=12,espera_extra_aceptable=1,
                      costo_observar_dia=150),
                      opciones_ensayo=[dict(accion="contratar",puesto="barra",inicio=8,fin=12)])

    def test_categorias(self):
        for valor, espera, ruido, etiqueta in (
                (100,1,0,"optima"), (0,1,0,"empate_practico"),
                (-5850,1,0,"aceptable"),(-5851,1,0,"inferior"),
                (10000,3,0,"excede_espera"), (0,1,20000,"inconclusa")):
            resultado = calificar(self.c,[serie(0),serie(valor,espera,ruido)],1,"desconocido")
            self.assertEqual(resultado["estado"], etiqueta)
            self.assertTrue(resultado["miran_desconocido"])

    def test_abstencion(self):
        for e in ("sin_modelo","falta_evidencia"):
            r = calificar(self.c,[serie(0),serie(400)],e,0)
            self.assertIsNone(r["aceptable"])
            self.assertIsNone(r["perdida_mxn"])
            self.assertFalse(r["miran_desconocido"])

    def test_rechazos(self):
        with self.assertRaises(ValueError):
            calificar(self.c,[serie(0),serie(100)],2,None)
        with self.assertRaises(ValueError):
            calificar(self.c,[serie(0),serie(100)[:-1]],1,None)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_pareado(self):
        configs = sesiones_comparables(self.c, list(range(28)))
        filas = []
        for cfg in configs.values():
            s = Sesion(cfg,":memory:")
            self.addCleanup(s.db.close)
            self.assertEqual(s.resumen()["personal"]["negocio"]["dias_en_juego"],78)
            self.assertNotIn("futuro_comun",json.dumps(s.resumen()))
            s.avanzar(dict(dias=2, accion="observar", prediccion="estable"))
            filas.append(s.datos["pos"])
        self.assertEqual(filas[0],filas[1])
        self.assertEqual(filas[0],filas[2])
