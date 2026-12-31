import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from sdsc import surtido, abasto
from sdsc.registros import generar
from sdsc.generar import escribir
from sdsc.api import Almacen,Malo
from sdsc.prueba import Sesion

RAIZ=Path(__file__).resolve().parents[1]


def caso(e="ambos",dias=12):
    c=abasto.variante(json.loads((RAIZ/"casos/vivo-roma.json").read_text()),"caducidad_larga")
    c=surtido.variante(c,e)
    c["fin"]=f"2024-01-{dias:02d}"
    c["cambios"].append(dict(tipo="abasto",desde="2024-01-01",pan_factor=.25))
    return c


class Surtido(unittest.TestCase):
    def test_extremos_oferta_y_memoria(self):
        p=surtido.BASE|dict(prob_acepta=1.)
        precios=dict(cortado=55,latte=65,capuchino=60,latte_frio=70,latte_avena=80)
        self.assertEqual(surtido.ofrecer("latte",lambda a:a=="cortado",precios,p,True),"cortado")
        self.assertIsNone(surtido.ofrecer("latte",lambda a:True,precios,p,False))
        self.assertIsNone(surtido.ofrecer("latte_avena",lambda a:True,precios,p,True))
        self.assertFalse(surtido.acepta(p,1.,0.))
        self.assertTrue(surtido.acepta(p,0.,.9))
        orig=dict(solicitado="latte",elegido="latte")
        sub=dict(solicitado="latte",elegido="cortado")
        falta=dict(solicitado="latte",elegido=None)
        self.assertEqual(surtido.severidad([orig],1.,p),0.)
        self.assertLess(surtido.severidad([sub],1.,p),surtido.severidad([falta],1.,p))
        self.assertGreater(surtido.severidad([falta,orig],1.,p),surtido.severidad([orig,falta],1.,p))
        self.assertGreater(surtido.actualizar(0.,1.,p),0.)
        self.assertLess(surtido.actualizar(.5,0.,p),.5)
        self.assertAlmostEqual(surtido.olvidar(1.,p|{"olvido_mediana_dias":1}),.5)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_sin_efecto_conserva_realidad(self):
        a,r=generar(caso("historico"))
        b,s=generar(caso("sin_efecto"))
        self.assertTrue(b.pop("muestra_surtido"))
        for k in ("surtido_real","experiencia_surtido_real","surtido_diario"):
            self.assertTrue(s.pop(k))
        self.assertEqual(a,b)
        self.assertEqual(r,s)

    @patch("sdsc.mundo.CALENTAMIENTO",0)
    def test_memoria_no_cambia_compra_en_primer_dia(self):
        a=caso("sin_efecto",1);b=caso("solo_memoria",1)
        t,r=generar(a);u,s=generar(b)
        self.assertEqual(t,u)
        self.assertEqual(r,s)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_pedido_elegido_y_balance(self):
        c=caso()
        t,r=generar(c)
        self.assertTrue(any(x["faltantes"]>0 for x in r["surtido_diario"]))
        self.assertTrue(any(x["sustituidas"]>0 for x in r["surtido_diario"]))
        self.assertTrue(any(x["desconfianza_media"]>0 for x in r["surtido_diario"]))
        visitas={(x["dia"],x["cliente"]):x["ticket"] for x in r["visitas"]}
        cobrado=Counter((x[0],x[1],x[3]) for x in r["lineas"])
        elegido=Counter((x["fecha"],visitas[x["fecha"],x["cliente"]],x["elegido"])
                      for x in r["surtido_real"] if x["pagado"] and x["elegido"] is not None)
        self.assertEqual(cobrado,elegido)
        for x in r["experiencia_surtido_real"]:
            self.assertEqual(x["faltantes"],x["sustituidas"]+x["omitidas"])
            self.assertTrue(0<=x["desconfianza_fin"]<=1)
        for f,k,i,e,u,m,z in r["inventario"]:
            self.assertAlmostEqual(i+e-u-m,z,places=5)
        self.assertTrue(all("cliente" not in x and "compromiso" not in x and "desconfianza_fin" not in x
                            for x in t["muestra_surtido"]))

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_intervencion_pasado_y_api(self):
        c=caso()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"casos";p.mkdir();(p/(c["id"]+".json")).write_text(json.dumps(c))
            escribir(c,tmp)
            a=Almacen(tmp)
            self.assertIn("surtido",a.capacidades(c["id"])["cambios"])
            self.assertIn("muestra_surtido",a.capacidades(c["id"])["fuentes"])
            self.assertGreater(a.consultar(c["id"],"muestra_surtido",{})["total"],0)
            for k in ("surtido_real","experiencia_surtido_real","surtido_diario"):
                self.assertTrue((Path(tmp)/"verdad"/c["id"]/(k+".csv")).exists())
                with self.assertRaises(Malo): a.consultar(c["id"],k,{})
            with self.assertRaises(Malo):
                a.experimentar(dict(caso=c["id"],hasta=c["fin"],cambio=dict(tipo="surtido",desde="2024-01-06",peso_retorno=0.)))
            e=a.experimentar(dict(caso=c["id"],hasta=c["fin"],cambio=dict(tipo="surtido",desde="2024-01-06",ofrecer_alternativas=False)))
            for k in ("pos","muestra_surtido","inventario"):
                x=a.consultar(c["id"],k,{"hasta":"2024-01-05"})["filas"]
                y=a.consultar(c["id"],k,{"hasta":"2024-01-05","experimento":e["id"]})["filas"]
                self.assertEqual(x,y)

    @patch("sdsc.mundo.CALENTAMIENTO",2)
    def test_custodio_observacion_prospectiva(self):
        c=caso()
        c["barrio"]["muestreo"]=1.
        with tempfile.TemporaryDirectory() as tmp:
            a=Sesion(c,str(Path(tmp)/"sesion.db"))
            try:
                self.assertIn("muestra_surtido",a.resumen()["prospectivas"])
                self.assertIn("ofrecer_alternativas",a.resumen()["politicas_surtido"])
                with self.assertRaises(ValueError): a.leer("muestra_surtido")
                a.medir("muestra_surtido",dict(dias=2,desde=8,hasta=11))
                self.assertEqual(a.resumen()["saldo"],3)
                self.assertEqual(a.leer("muestra_surtido"),[])
                with self.assertRaises(ValueError):
                    a.avanzar(dict(dias=2,accion="surtido",plan={"peso_retorno":0.},prediccion="x"))
                a.avanzar(dict(dias=2,accion="surtido",plan={"ofrecer_alternativas":False},prediccion="menos sustituciones"))
                filas=a.leer("muestra_surtido")
                self.assertTrue(filas)
                self.assertTrue(all(x["fecha"]>c["fin"] and "08:00"<=x["hora"]<"11:00" for x in filas))
                self.assertTrue(all(x["ofertas"]==0 for x in filas))
                self.assertEqual(a.resumen()["cupo"],1)
            finally:
                a.db.close()


if __name__=="__main__":
    unittest.main()
