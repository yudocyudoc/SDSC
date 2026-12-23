from unittest import TestCase
from sdsc.informe_ensayo import ficha, informe
from sdsc.precision import negocio
from sdsc.evaluar_personal import REPETICIONES


class Informe(TestCase):
    def setUp(self):
        self.c = negocio("barrio-pagos")
        self.filas = [[dict(margen=v, margen28=v, espera=1) for _ in range(REPETICIONES)]
                      for v in (0, 8000, 1000, 900)]
        self.estado = dict(cfg=dict(fin="2027-01-26"), saldo=7,
            eventos=[dict(tabla=k, inicio="2027-01-25",fin="2027-01-29",desde=8,hasta=11)
                     for k in ("pico","cronometro")])

    def test_cumplimiento(self):
        base = dict(conclusion="sin_modelo")
        a,b = [ficha(self.c,self.filas,dict(base,miran=m),self.estado) for m in ("desconocido",0)]
        self.assertEqual(a["resultado"],b["resultado"])
        self.assertNotEqual(a["cumplimiento_miran"],b["cumplimiento_miran"])
        self.assertEqual(a["recursos"]["observacion_mxn"],300)
        self.assertIsNone(a["margen_recorrido_vs_mantener_mxn"])

    def test_resumen(self):
        a = ficha(self.c,self.filas,dict(conclusion="cambiar",opcion=self.c["opciones_ensayo"][0]),
                  self.estado,[dict(margen=7500,margen28=500,observacion=300)]*REPETICIONES)
        b = ficha(self.c,self.filas,dict(conclusion="conviene_mantener"),self.estado)
        e = {"error":"sin datos"}
        r = informe(dict(uno=dict(buffalo=b,regla=b,mantener=b),
                         dos=dict(buffalo=a,regla=b,mantener=b),
                         tres=dict(buffalo=e,regla=b,mantener=b)))
        self.assertEqual(r["casos"][0]["id"],"dos")
        self.assertEqual(r["comparables"],2)
        self.assertEqual(r["totales"]["buffalo"]["errores"],1)
        self.assertEqual(r["perdida_media_pareada_mxn"]["buffalo"],4000)
        self.assertEqual(r["perdida_media_pareada_mxn"]["regla"],8000)
