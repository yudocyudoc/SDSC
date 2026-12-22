"""Fachada del custodio. Un proceso por caso, sin rutas de archivos ni catálogo global."""
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import hmac
import secrets
import sqlite3

from . import barrio
from .registros import generar

# Proyecciones explícitas. Nunca exponer folios correlativos del motor.
COLUMNAS = {
    **barrio.COLUMNAS,
    "pos": "fecha hora articulo cantidad precio_unitario pago",
    "contexto": "fecha dia_semana festivo lluvia_mm temp_max",
    "sensor": "fecha hora entradas personas_en_fila",
    "salon": "fecha hora mesas plazas ocupadas sentados limpieza",
    "comandas": "fecha hora_emision hora_cierre articulo",
}
COSTOS = dict(banqueta=2,muestra=3,terminal=2,entrevista=0,pos=0, contexto=1, sensor=2, salon=4, comandas=2)


class Sesion:
    def __init__(self, cfg, archivo, motor=generar, presupuesto=6, cupo=2):
        self.motor = motor
        # HTTPServer procesa una petición a la vez, incluso si corre en otro hilo.
        self.db = sqlite3.connect(archivo, check_same_thread=False)
        self.db.execute("create table if not exists estado(id integer primary key, datos text)")
        inicial = dict(cfg=cfg, cupo=cupo, saldo=presupuesto, tablas=["pos"], eventos=[], sal=secrets.token_hex(32))
        self.db.execute("insert or ignore into estado values(1,?)", (json.dumps(inicial),))
        self.db.commit()
        self.estado = json.loads(self.db.execute("select datos from estado where id=1").fetchone()[0])
        if self.estado["cfg"]["id"] != cfg["id"] or self.estado["cfg"]["semilla"] != cfg["semilla"]:
            raise ValueError("base de sesión ajena")
        self.datos = self.motor(self.estado["cfg"])[0]
        self.folios = {}

    def guardar(self, estado):
        with self.db:
            self.db.execute("update estado set datos=? where id=1", (json.dumps(estado),))
        self.estado = estado

    def resumen(self):
        e = self.estado
        return dict(hasta=e["cfg"]["fin"], saldo=e["saldo"], cupo=e["cupo"],
                    autorizadas=e["tablas"], tarifas={k:v for k,v in COSTOS.items() if k in self.datos},
                    unidades={k:v for k,v in barrio.UNIDADES.items() if k in self.datos})

    def medir(self, tabla):
        e = self.estado
        if tabla not in COSTOS or tabla not in self.datos:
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
        if tabla not in self.estado["tablas"] or tabla not in COLUMNAS:
            raise ValueError
        return self._proyectar(tabla, self.datos)

    def _proyectar(self, tabla, datos):
        filas = []
        for x in datos[tabla]:
            fila = {k:x[k] for k in COLUMNAS[tabla].split()}
            if "ticket_id" in x:
                ticket = x["ticket_id"]
                if ticket not in self.folios:
                    self.folios[ticket] = hmac.digest(bytes.fromhex(self.estado["sal"]), ticket.encode(), "sha256").hex()[:24]
                fila["ticket_id"] = self.folios[ticket]
            filas.append(fila)
        return filas

    def avanzar(self, peticion):
        e = self.estado
        if not e["cupo"] or set(peticion) != {"dias","accion","prediccion"}:
            raise ValueError
        dias, accion, pred = (peticion[k] for k in ("dias","accion","prediccion"))
        if type(dias) is not int or not 1 <= dias <= 28 or not isinstance(pred,str) or not pred.strip():
            raise ValueError
        acciones = {"observar":None, "caja_rapida":dict(tipo="local", demora_caja=.7),
                    "estacion_extra":dict(tipo="estaciones",numero=e["cfg"]["estaciones"]+1),
                    "descuento":dict(tipo="precio",factor=.9)}
        if not isinstance(accion,str) or accion not in acciones:
            raise ValueError
        cfg = json.loads(json.dumps(e["cfg"]))
        ayer = date.fromisoformat(cfg["fin"])
        fechas = [(ayer + timedelta(days=i+1)).isoformat() for i in range(dias)]
        cfg["fin"] = fechas[-1]
        for f in fechas:
            cfg.setdefault("innovaciones", {})[f] = secrets.randbits(63)
        if acciones[accion]:
            cfg["cambios"].append(dict(acciones[accion], desde=fechas[0], hasta=fechas[-1]))
        datos = self.motor(cfg)[0]
        for k in COLUMNAS.keys() & self.datos.keys():
            if datos[k][:len(self.datos[k])] != self.datos[k]:
                raise RuntimeError("historial modificado")
        for tabla in e["tablas"]:
            json.dumps(self._proyectar(tabla, datos), allow_nan=False)
        self.guardar(dict(e, cfg=cfg, cupo=e["cupo"]-1,
                          eventos=e["eventos"]+[dict(peticion, desde=fechas[0], hasta=fechas[-1])]))
        self.datos = datos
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
                    salida = sesion.medir(self.path[7:])
                else:
                    raise ValueError
            except (ValueError,TypeError,RecursionError):
                return self.responder(400,{"error":"solicitud no permitida"})
            except Exception:
                return self.responder(500,{"error":"operación incompleta"})
            self.responder(200,salida)

        do_GET = do_POST = gestionar

    return HTTPServer(("127.0.0.1",puerto),Handler)
