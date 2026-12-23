"""Fachada del custodio. Un proceso por caso, sin rutas de archivos ni catálogo global."""
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import hmac
import secrets
import sqlite3

from . import barrio, pagos, personal, ensayo, personal_v2 as v2
from .mundo import horario

from .registros import generar

CAMPO = {"pico", "cronometro", "banqueta", "muestra", "observacion"}

# Proyecciones explícitas. Nunca exponer folios correlativos del motor.
COLUMNAS = {
    **barrio.COLUMNAS,
    "pos": "fecha hora articulo cantidad precio_unitario pago",
    "contexto": "fecha dia_semana festivo lluvia_mm temp_max",
    "sensor": "fecha hora entradas personas_en_fila",
    "salon": "fecha hora mesas plazas ocupadas sentados limpieza",
    "comandas": "fecha hora_emision hora_cierre articulo",
}
COSTOS = dict(**v2.COSTOS, observacion=3,cobros=1,cortes=1,banco=2,banqueta=2,muestra=3,terminal=2,entrevista=0,pos=0, contexto=1, sensor=2, salon=4, comandas=2)


class Sesion:
    def __init__(self, cfg, archivo, motor=generar, presupuesto=6, cupo=2):
        self.motor = motor
        self.columnas = COLUMNAS.copy()
        self.unidades = barrio.UNIDADES.copy()
        if "pagos" in cfg:
            self.columnas.update(pagos.COLUMNAS)
            self.unidades.update(pagos.UNIDADES)
        # HTTPServer procesa una petición a la vez, incluso si corre en otro hilo.
        self.db = sqlite3.connect(archivo, check_same_thread=False)
        self.db.execute("create table if not exists estado(id integer primary key, datos text)")
        cfg = json.loads(json.dumps(cfg))
        if "barrio" in cfg:
            cfg["barrio"]["agenda"] = []
        self.limitada = ensayo.activo(cfg)
        if self.limitada:
            presupuesto, cupo = ensayo.PUNTOS, ensayo.AVANCES
            cfg["corte_ensayo"] = cfg["fin"]
            negocio = cfg["negocio_declarado"]
            if negocio.setdefault("dias_en_juego", 78) != 78:
                raise ValueError("Horizonte distinto al del ensayo")
            ensayo.validar(cfg)
        self.v2 = cfg.get("interfaz_personal", 1) == 2
        if self.v2:
            v2.preparar(cfg)
            self.columnas.update(v2.COLUMNAS)
            self.unidades.update(v2.UNIDADES)
        inicial = dict(cfg=cfg, cupo=cupo, saldo=presupuesto, tablas=["pos"], eventos=[], sal=secrets.token_hex(32))
        self.db.execute("insert or ignore into estado values(1,?)", (json.dumps(inicial),))
        self.db.commit()
        self.estado = json.loads(self.db.execute("select datos from estado where id=1").fetchone()[0])
        if self.estado["cfg"]["id"] != cfg["id"] or self.estado["cfg"]["semilla"] != cfg["semilla"]:
            raise ValueError("base de sesión ajena")
        if "barrio" in cfg and "agenda" not in self.estado["cfg"].get("barrio", {}):
            self.db.close()
            raise ValueError("Sesión anterior al muestreo prospectivo. Usar otra base.")
        if (self.estado["cfg"].get("interfaz_personal", 1) != cfg.get("interfaz_personal", 1)
                or self.limitada != ensayo.activo(self.estado["cfg"])):
            self.db.close()
            raise ValueError("Use otra sesión para cambiar de versión")
        if self.limitada:
            self.columnas = {k:v for k,v in self.columnas.items() if k in ensayo.FUENTES}
        self.datos, self._extras = self.generar(self.estado["cfg"])
        self.folios = {}

    def generar(self, cfg):
        datos = self.motor(cfg)[0]
        extras = [t for t in datos.get("turnos", []) if t["persona_id"] == "__extra__"]
        if self.limitada:
            datos = {k:v for k,v in datos.items() if k in ensayo.FUENTES}
        return datos, extras

    def guardar(self, estado):
        with self.db:
            self.db.execute("update estado set datos=? where id=1", (json.dumps(estado),))
        self.estado = estado

    def resumen(self):
        e = self.estado
        adicional = {}
        if self.limitada:
            adicional.update(dias_restantes=ensayo.restantes(e["cfg"]), dias_totales=ensayo.DIAS,
                             puntos_totales=ensayo.PUNTOS, avances_totales=ensayo.AVANCES)
        if "barrio" in e["cfg"]:
            oferta = personal.oferta(e["cfg"])
            oferta["nomina_extra"] = [dict(fecha=t["fecha"], mxn=round(
                (int(t["salida"][:2])*60+int(t["salida"][3:5]) -
                 int(t["entrada"][:2])*60-int(t["entrada"][3:5])) * oferta["salario_hora_mxn"]/60, 2))
                for t in self._extras]
            if self.v2:
                v2.oferta(e["cfg"], oferta)
            adicional["personal"] = oferta
        return dict(**adicional, hasta=e["cfg"]["fin"], saldo=e["saldo"], cupo=e["cupo"],
                    agenda=e["cfg"].get("barrio", {}).get("agenda", []),
                    prospectivas=sorted(CAMPO.intersection(self.datos)),
                    autorizadas=e["tablas"], tarifas={k:v for k,v in COSTOS.items() if k in self.datos},
                    unidades={k:v for k,v in self.unidades.items() if k in self.datos})

    def programar(self, tabla, plan):
        e = self.estado
        if not isinstance(plan, dict) or set(plan) not in ({"dias","desde","hasta"}, {"dias","desde","hasta","fechas"}):
            raise ValueError
        dias, desde, hasta = (plan[k] for k in ("dias","desde","hasta"))
        if not all(type(n) is int for n in (dias,desde,hasta)):
            raise ValueError
        if not 1 <= dias <= min(28,28*e["cupo"]) or not 7 <= desde < hasta <= 20:
            raise ValueError
        if self.limitada and dias > ensayo.restantes(e["cfg"]):
            raise ValueError
        cfg = json.loads(json.dumps(e["cfg"]))
        agenda = cfg["barrio"]["agenda"]
        inicio = date.fromisoformat(cfg["fin"]) + timedelta(days=1)
        fin = inicio + timedelta(days=dias-1)
        seleccion = plan.get("fechas")
        if "fechas" in plan:
            validas = {(inicio+timedelta(days=i)).isoformat() for i in range(dias)}
            if (not isinstance(seleccion, list) or not seleccion or
                    any(not isinstance(f, str) or f not in validas for f in seleccion)
                    or len(set(seleccion)) != len(seleccion)):
                raise ValueError
            for f in seleccion:
                a, b = horario(date.fromisoformat(f))
                if max(desde*3600, a) >= min(hasta*3600, b):
                    raise ValueError
        if not any(max(desde*3600, a) < min(hasta*3600, b)
                   for a,b in (horario(inicio+timedelta(days=i)) for i in range(dias))):
            raise ValueError
        nueva = dict(tabla=tabla, inicio=inicio.isoformat(), fin=fin.isoformat(),
                     desde=desde, hasta=hasta)
        if seleccion:
            nueva["fechas"] = sorted(seleccion)
        if nueva in agenda:
            return self.resumen()
        if any(a["tabla"]==tabla and a["fin"]>=nueva["inicio"] and
               a["desde"]<hasta and desde<a["hasta"] and
               any(a["inicio"] <= f <= a["fin"] and f in a.get("fechas", [f])
                   for f in nueva.get("fechas", [(inicio+timedelta(days=i)).isoformat() for i in range(dias)]))
               for a in agenda):
            raise ValueError
        saldo = e["saldo"] - COSTOS[tabla]
        if saldo < 0:
            raise ValueError
        agenda.append(nueva)
        tablas = list(dict.fromkeys(e["tablas"]+[tabla]))
        self.guardar(dict(e, cfg=cfg, saldo=saldo, tablas=tablas, eventos=e["eventos"]+[nueva]))
        return self.resumen()

    def medir(self, tabla, plan=None):
        e = self.estado
        if tabla not in COSTOS or tabla not in self.datos:
            raise ValueError
        if tabla in CAMPO:
            return self.programar(tabla, plan)
        if plan is not None:
            raise ValueError
        if tabla not in e["tablas"]:
            saldo = e["saldo"] - COSTOS[tabla]
            if saldo < 0:
                raise ValueError
            # Confirmar que se puede entregar antes de persistir el cobro.
            json.dumps(self._proyectar(tabla, self.datos), allow_nan=False)
            self.guardar(dict(e, saldo=saldo, tablas=e["tablas"]+[tabla],
                              eventos=e["eventos"]+[dict(tabla=tabla, hasta=e["cfg"]["fin"])]))
        return self.resumen()

    def leer(self, tabla):
        if tabla not in self.estado["tablas"] or tabla not in self.columnas:
            raise ValueError
        return self._proyectar(tabla, self.datos)

    def _proyectar(self, tabla, datos):
        filas = []
        for x in datos[tabla]:
            fila = {k:x[k] for k in self.columnas[tabla].split()}
            if x.get("ticket_id"):
                ticket = x["ticket_id"]
                if ticket not in self.folios:
                    self.folios[ticket] = hmac.digest(bytes.fromhex(self.estado["sal"]), ticket.encode(), "sha256").hex()[:24]
                fila["ticket_id"] = self.folios[ticket]
            filas.append(fila)
        return filas

    def avanzar(self, peticion):
        e = self.estado
        laboral = peticion.get("accion") in (personal.ACCIONES + (v2.ACCIONES if self.v2 else ()))
        claves = {"dias","accion","prediccion"}
        if laboral:
            claves.add("plan")
        if not e["cupo"] or set(peticion) != claves:
            raise ValueError
        dias, accion, pred = (peticion[k] for k in ("dias","accion","prediccion"))
        if type(dias) is not int or not 1 <= dias <= 28 or not isinstance(pred,str) or not pred.strip():
            raise ValueError
        acciones = {"observar":None, "caja_rapida":dict(tipo="local", demora_caja=.7),
                    "estacion_extra":dict(tipo="estaciones",numero=e["cfg"]["estaciones"]+1),
                    "descuento":dict(tipo="precio",factor=.9)}
        if not isinstance(accion,str) or (not laboral and accion not in acciones):
            raise ValueError
        if self.limitada and dias > ensayo.restantes(e["cfg"]):
            raise ValueError
        cfg = json.loads(json.dumps(e["cfg"]))
        ayer = date.fromisoformat(cfg["fin"])
        fechas = [(ayer + timedelta(days=i+1)).isoformat() for i in range(dias)]
        cfg["fin"] = fechas[-1]
        for f in fechas:
            if self.limitada and "futuro_comun" in cfg:
                semilla = cfg["futuro_comun"][f]
            else:
                semilla = secrets.randbits(63)
            cfg.setdefault("innovaciones", {})[f] = semilla
        if self.limitada:
            if accion not in ensayo.ACCIONES:
                raise ValueError
            if laboral:
                ensayo.aplicar_peticion(cfg, accion, peticion["plan"], fechas)
        elif laboral:
            if "barrio" not in cfg:
                raise ValueError
            interfaz = v2 if accion in v2.ACCIONES else personal
            interfaz.aplicar(cfg, accion, peticion["plan"], fechas)
        elif acciones[accion]:
            cfg["cambios"].append(dict(acciones[accion], desde=fechas[0], hasta=fechas[-1]))
        datos, extras = self.generar(cfg)
        for k in self.columnas.keys() & self.datos.keys():
            if self.v2 and k in ("declaraciones", "competencias"):
                continue  # Son fotos de la plantilla vigente, no registros históricos.
            if datos[k][:len(self.datos[k])] != self.datos[k]:
                raise RuntimeError("historial modificado")
        for tabla in e["tablas"]:
            json.dumps(self._proyectar(tabla, datos), allow_nan=False)
        self.guardar(dict(e, cfg=cfg, cupo=e["cupo"]-1,
                          eventos=e["eventos"]+[dict(peticion, desde=fechas[0], hasta=fechas[-1])]))
        self.datos, self._extras = datos, extras
        return self.resumen()


def servidor(sesion, clave, puerto=8011):
    if not clave.isascii() or len(clave)<32:
        raise ValueError("se requiere clave privada de al menos 32 caracteres ASCII")

    class Handler(BaseHTTPRequestHandler):
        def responder(self, codigo, contenido):
            b = json.dumps(contenido,ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def gestionar(self):
            if not secrets.compare_digest(self.headers.get("Authorization","").encode(), ("Bearer "+clave).encode()):
                return self.responder(401,{})
            try:
                if self.command == "GET" and self.path == "/estado":
                    salida = sesion.resumen()
                elif self.command == "GET" and self.path.startswith("/datos/"):
                    salida = sesion.leer(self.path[7:])
                elif self.command == "POST" and self.path == "/experimento":
                    n = int(self.headers.get("Content-Length","0"))
                    if not 0 < n <= 2048:
                        raise ValueError
                    p = json.loads(self.rfile.read(n))
                    if not isinstance(p,dict):
                        raise ValueError
                    salida = sesion.avanzar(p)
                elif self.command == "POST" and self.path.startswith("/medir/"):
                    n = int(self.headers.get("Content-Length","0"))
                    if not 0 <= n <= 2048:
                        raise ValueError
                    plan = json.loads(self.rfile.read(n)) if n else None
                    salida = sesion.medir(self.path[7:], plan)
                else:
                    raise ValueError
            except (ValueError,TypeError,RecursionError):
                return self.responder(400,{"error":"solicitud no permitida"})
            except Exception:
                return self.responder(500,{"error":"operación incompleta"})
            self.responder(200,salida)

        do_GET = do_POST = gestionar

    return HTTPServer(("127.0.0.1",puerto),Handler)
