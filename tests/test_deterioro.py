import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch

from sdsc import deterioro
from sdsc.generar import escribir
from sdsc.generar_deterioro import construir
from sdsc.mundo import simular
from sdsc.registros import generar

CASOS = Path(__file__).resolve().parents[1]/"casos"


def caso(dias=4):
    c=json.loads((CASOS/"vivo-roma.json").read_text())
    c["fin"]=(date.fromisoformat(c["inicio"])+timedelta(days=dias-1)).isoformat()
    return c


class Deterioro(unittest.TestCase):
    def test_balance_extremos_y_monotonia(self):
        p=deterioro.BASE | dict(carga_inicial=.4)
        s=deterioro.Condicion(p,2)
        for uso, mant in ((0,0),(100,0),(1e8,0),(0,600),(0,1e9)):
            r=s.cerrar(uso,mant)
            self.assertAlmostEqual(r["carga_inicio"]+r["incremento"]-r["recuperacion"],r["carga_fin"])
            self.assertTrue(0<=s.carga<=1)
            if mant==0: self.assertGreaterEqual(r["carga_fin"],r["carga_inicio"])
            if uso==0: self.assertLessEqual(r["carga_fin"],r["carga_inicio"])
        self.assertEqual(s.carga,0.)

    def test_mismo_uso_mas_mantenimiento_menor_carga(self):
        p=deterioro.BASE | dict(carga_inicial=.4)
        a,b=(deterioro.Condicion(p,2) for _ in range(2))
        for _ in range(20):
            a.cerrar(180,30*60)
            b.cerrar(180,3*60)
        self.assertLess(a.carga,b.carga)
        inicial=b.carga
        for _ in range(20): b.cerrar(180,30*60)
        self.assertLess(b.carga,inicial)

    def test_canales_independientes_y_alcance(self):
        p=deterioro.parametros(deterioro.variante({"operacion":{}}, "solo_tiempo"))
        a=deterioro.Condicion(p|{"carga_inicial":1},2)
        self.assertEqual(a.extra_s(40),20)
        self.assertEqual(a.factor_calidad(True),1)
        p=deterioro.parametros(deterioro.variante({"operacion":{}}, "solo_calidad"))
        b=deterioro.Condicion(p|{"carga_inicial":1},2)
        self.assertEqual(b.extra_s(40),0)
        self.assertEqual(b.factor_calidad(True),.75)
        self.assertEqual(b.factor_calidad(False),1)

    def test_validacion(self):
        for x in (None, [], {"x":1}, {"carga_inicial":-1},
                  {"extracciones_escala":0}, {"minutos_mantenimiento_escala":True},
                  {"demora_max":float("inf")}, {"perdida_calidad_max":1.1}):
            with self.assertRaises(ValueError):
                deterioro.parametros({"operacion":{},"deterioro":x})
        with self.assertRaises(ValueError): deterioro.parametros({"deterioro":{}})

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_estado_sin_efecto_no_altera_registros(self):
        c=caso()
        a,r=generar(c)
        b,s=generar(deterioro.variante(c,"sin_efecto"))
        traza=s.pop("condicion_real")
        self.assertEqual(a,b)
        self.assertEqual(r,s)
        self.assertTrue(all(x["extra_estacion_s"]==0 and x["factor_calidad_espresso"]==1 for x in traza))
        for x,y in zip(traza,r["operacion"]):
            self.assertAlmostEqual(x["mantenimiento_s"],y["mantenimiento_hecha_s"])
            self.assertAlmostEqual(x["deuda_mantenimiento_s"],y["mantenimiento_pendiente_s"])

    @patch("sdsc.mundo.CALENTAMIENTO",0)
    def test_calidad_sola_no_cambia_servicio_primer_dia(self):
        c=caso(1)
        c["traza_servicio"]=True
        a=deterioro.variante(c,"sin_efecto")
        b=deterioro.variante(c,"solo_calidad")
        for x in (a,b): x["deterioro"]["carga_inicial"]=.8
        r,s=simular(a),simular(b)
        self.assertEqual(r["servicio_real"],s["servicio_real"])
        self.assertEqual(r["visitas"],s["visitas"])
        t=s["condicion_real"][0]
        self.assertAlmostEqual(t["factor_calidad_espresso"],.8)
        grupos={x["persona"] for x in s["bebidas"] if x["articulo"]!="cafe_del_dia"}
        self.assertEqual(t["grupos_espresso"],len(grupos))

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_traza_privada_y_pasado_comun(self):
        from herramientas.diagnostico_deterioro import configurar
        a=configurar("roma","ambos",False)
        b=configurar("roma","ambos",True)
        for c in (a,b): c["fin"]="2024-01-04"
        r,s=simular(a),simular(b)
        self.assertEqual(r,s)
        with tempfile.TemporaryDirectory() as d:
            escribir(a,d)
            self.assertTrue((Path(d)/"verdad"/a["id"]/"condicion_real.csv").is_file())
            self.assertFalse((Path(d)/"datos"/a["id"]/"condicion_real.csv").exists())

    def test_configuraciones_cruzadas(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            kw=dict(perfiles=["historico","retorno_debil"],llegadas_perfiles=["historico","grupos_portland"],
                    servicio_perfiles=["historico","caja_santa_fe"])
            m=construir(CASOS,["historico","ambos"],93,a,**kw)
            self.assertEqual(m,construir(CASOS,["historico","ambos"],93,b,**kw))
            self.assertEqual(len(m),80)
            c=[json.loads((Path(a)/x["archivo"]).read_text()) for x in m if x["zona"]=="roma"]
            self.assertEqual(len({json.dumps(x["semillas"]) for x in c}),1)


if __name__=="__main__":
    unittest.main()
