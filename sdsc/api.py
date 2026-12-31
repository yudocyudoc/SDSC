"""API local de consulta. Uso: python -m sdsc.api [puerto]

GET  /casos                                    casos, tablas, columnas y fechas
GET  /capacidades/{caso}                       fuentes presentes y cambios permitidos
GET  /datos/{caso}/{tabla}?desde&hasta&...     filas; cualquier columna sirve de filtro
POST /experimentos                             {"caso", "cambio", "hasta", "prediccion"}
GET  /datos/{caso}/{tabla}?experimento={id}    los mismos registros, con el cambio aplicado
"""
import csv
import hashlib
import json
import sqlite3
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qsl, unquote, urlsplit

from .mundo import CambioInvalido
from .registros import TABLAS as BASE, EXTRAS, generar

from . import pagos, barrio

EXTRAS = EXTRAS | {k:v.split() for k,v in barrio.COLUMNAS.items()} | {k:v.split() for k,v in pagos.COLUMNAS.items()}
TABLAS = BASE | EXTRAS

NUM = {"pedidas","faltantes","ofertas","sustituidas","omitidas","formados","articulos_pendientes","salidas","peatones","integrantes","espera_min","cantidad_confirmada","parte","propina","importe","comision","fondo","contado","esperado","diferencia","grupo","mesas","plazas","ocupadas","sentados","limpieza","no_se_formo","abandono","sin_mesa","gastos_app","nomina","variable","fijo","refuerzo","cantidad", "precio_unitario", "precio", "entradas", "personas_en_fila", "estrellas", "festivo", "lluvia_mm", "temp_max"}
# lo que una persona dueña podría probar en su negocio
CAMBIOS = {
    "surtido": {"ofrecer_alternativas"},
    "abasto": {"punto_factor", "meta_factor", "pan_factor"},
    "operacion": {"lote", "orientacion", "tareas", "justicia"},
    "local": {"mesas","delivery","adaptar","umbral_fila","limpieza","demora_caja"},
    "plantilla": {"quitar", "agregar"}, "precio": {"factor", "articulos"}, "estaciones": {"numero"},
}


class Malo(Exception):
    def __init__(self, texto, codigo=400):
        super().__init__(texto)
        self.codigo = codigo


class Almacen:
    def __init__(self, raiz="."):
        self.raiz, self.bases, self.candado = Path(raiz), {}, Lock()

    def casos(self):
        return sorted(p.name for p in (self.raiz / "datos").iterdir() if p.is_dir())

    def ubicacion(self, caso):
        if caso not in self.casos():
            raise Malo("caso desconocido", 404)
        ruta = self.raiz / "datos" / caso / "ubicacion.json"
        if not ruta.is_file():
            raise Malo("ubicación no registrada", 404)
        return json.loads(ruta.read_text(encoding="utf-8"))

    def capacidades(self, caso):
        if caso not in self.casos():
            raise Malo("caso desconocido",404)
        cfg = json.loads((self.raiz/"casos"/f"{caso}.json").read_text(encoding="utf-8"))
        fuentes = [t for t in TABLAS if (self.raiz/"datos"/caso/f"{t}.csv").is_file()]
        cambios = {k:sorted(v) for k,v in CAMBIOS.items()
                   if k not in ("abasto","local","operacion","surtido") or k in cfg}
        return dict(caso=caso, fuentes=fuentes, cambios=cambios)

    def _base(self, tablas):
        db = sqlite3.connect(":memory:", check_same_thread=False)
        for t, cols in TABLAS.items():
            db.execute(f"create table {t} ({', '.join(c + (' numeric' if c in NUM else ' text') for c in cols)})")
            db.executemany(f"insert into {t} values ({','.join('?' * len(cols))})", ([str(f[c]) if c=="pago_observado" and type(f.get(c)) is bool else f.get(c)
                             for c in cols] for f in tablas.get(t, [])))
            if "fecha" in cols:
                db.execute(f"create index i_{t} on {t}(fecha)")
        return db

    def base(self, caso, exp=None):
        if caso not in self.casos():
            raise Malo("caso desconocido", 404)
        if (caso, exp) not in self.bases:
            if exp:
                ruta = self.raiz / "experimentos" / f"{exp}.json"
                if not exp.isalnum() or not ruta.exists() or (e := json.loads(ruta.read_text(encoding="utf-8")))["caso"] != caso:
                    raise Malo("experimento desconocido", 404)
                tablas = generar(self._config(e))[0]
            else:
                tablas = {}
                for t in TABLAS:
                    if t in EXTRAS and not (self.raiz / "datos" / caso / f"{t}.csv").exists():
                        continue
                    with open(self.raiz / "datos" / caso / f"{t}.csv", encoding="utf-8", newline="") as a:
                        tablas[t] = list(csv.DictReader(a))
            self.bases[caso, exp] = self._base(tablas)
        return self.bases[caso, exp]

    def _config(self, e):
        cfg = json.loads((self.raiz / "casos" / f"{e['caso']}.json").read_text(encoding="utf-8"))
        cfg["cambios"] = cfg["cambios"] + ([e["cambio"]] if e["cambio"] else [])
        cfg["fin"] = max(cfg["fin"], e["hasta"])
        return cfg

    def consultar(self, caso, tabla, q):
        with self.candado:
            return self._consultar(caso, tabla, dict(q))

    def _consultar(self, caso, tabla, q):
        if tabla not in TABLAS:
            raise Malo("tabla desconocida", 404)
        db = self.base(caso, q.pop("experimento", None))
        try:
            limite, salto = int(q.pop("limite", 10000)), int(q.pop("salto", 0))
        except ValueError:
            raise Malo("limite y salto deben ser enteros") from None
        if not 1 <= limite <= 100000 or salto < 0:
            raise Malo("limite va de 1 a 100000 y salto no puede ser negativo")
        cond, vals = [], []
        for k, v in q.items():
            if k in ("desde", "hasta"):
                if "fecha" not in TABLAS[tabla]:
                    raise Malo("la tabla no tiene fecha")
                fecha(v)
                cond.append(f"fecha {'>=' if k == 'desde' else '<='} ?")
            elif k in TABLAS[tabla]:
                cond.append(f"{k} = ?")
            else:
                raise Malo(f"filtro desconocido: {k}")
            vals.append(v)
        w = " where " + " and ".join(cond) if cond else ""
        total = db.execute(f"select count(*) from {tabla}{w}", vals).fetchone()[0]
        filas = db.execute(f"select * from {tabla}{w} order by rowid limit ? offset ?", vals + [limite, salto]).fetchall()
        return {"caso": caso, "tabla": tabla, "total": total, "filas": [dict(zip(TABLAS[tabla], f)) for f in filas]}

    def resumen(self):
        with self.candado:
            out = []
            for c in self.casos():
                db = self.base(c)
                out.append({"caso": c, "tablas": {t: dict(zip(("filas", "desde", "hasta"), db.execute(f"select count(*), min(fecha), max(fecha) from {t}" if "fecha" in cols else f"select count(*), NULL, NULL from {t}").fetchone())) | {"columnas": cols} for t, cols in TABLAS.items()}})
            return out

    def experimentar(self, p):
        if not isinstance(p, dict) or set(p) - {"caso", "cambio", "hasta", "prediccion"} or p.get("caso") not in self.casos():
            raise Malo("se espera caso, cambio, hasta y, si quieres, prediccion")
        c = p.get("cambio")
        if c is not None:
            if not isinstance(c, dict) or c.get("tipo") not in CAMBIOS or "desde" not in c:
                raise Malo(f"cambio necesita desde y un tipo: {', '.join(CAMBIOS)}")
            if set(c) - {"tipo", "desde", "hasta"} - CAMBIOS[c["tipo"]]:
                raise Malo("campo desconocido en cambio")
            if c["tipo"] == "estaciones" and (type(c.get("numero")) is not int or not 1 <= c["numero"] <= 20):
                raise Malo("numero va de 1 a 20")
            if c["tipo"] == "precio" and (type(c.get("factor")) not in (int, float) or not 0.1 <= c["factor"] <= 10):
                raise Malo("factor va de 0.1 a 10")
            fecha(c["desde"])
            if "hasta" in c:
                fecha(c["hasta"])
                if c["hasta"] < c["desde"]:
                    raise Malo("hasta precede a desde")
        e = {"caso": p["caso"], "cambio": c, "hasta": fecha(p.get("hasta")), "prediccion": p.get("prediccion")}
        with self.candado:
            cfg = self._config(e)
            if c and c["tipo"] == "surtido":
                from .surtido import parametros, politica
                try:
                    base=parametros(cfg)
                    if base is None:
                        raise ValueError("el caso no admite política de surtido")
                    politica(base,[c])
                except (ValueError,TypeError) as exc:
                    raise Malo(str(exc)) from None
            if c and c["tipo"] == "abasto":
                from .abasto import parametros, politica
                try:
                    base = parametros(cfg)
                    if base is None:
                        raise ValueError("el caso no admite política de abasto")
                    politica(base,[c])
                except (ValueError,TypeError) as exc:
                    raise Malo(str(exc)) from None
            if c and c["tipo"] == "operacion":
                from .operacion import validar
                if "operacion" not in cfg or not CAMBIOS["operacion"].intersection(c):
                    raise Malo("se requiere caso con operacion y cambio")
                try:
                    base=cfg["operacion"]
                    validar({k:base[k] | c.get(k,{}) for k in base})
                except (ValueError,KeyError,TypeError) as exc:
                    raise Malo(str(exc)) from None
            if c and c["tipo"] == "local":
                from .local import validar
                if "local" not in cfg or not CAMBIOS["local"].intersection(c):
                    raise Malo("se requiere caso ampliado y cambio operativo")
                try:
                    validar(cfg["local"] | c)
                except ValueError as exc:
                    raise Malo(str(exc)) from None
            if not 0 <= (date.fromisoformat(cfg["fin"]) - date.fromisoformat(cfg["inicio"])).days <= 730:
                raise Malo("hasta queda a más de dos años del inicio")
            e["id"] = hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
            try:
                tablas = generar(cfg)[0]
            except CambioInvalido as x:
                raise Malo(str(x)) from None
            except (KeyError, TypeError, ValueError, AttributeError, IndexError, ZeroDivisionError):
                raise Malo("el cambio no se pudo simular; revisa sus campos") from None
            carpeta = self.raiz / "experimentos"
            carpeta.mkdir(exist_ok=True)
            (carpeta / f"{e['id']}.json").write_text(json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")
            self.bases[e["caso"], e["id"]] = self._base(tablas)
        return e


def fecha(x):
    try:
        if date.fromisoformat(x).isoformat() == x:
            return x
    except (TypeError, ValueError):
        pass
    raise Malo("las fechas van como AAAA-MM-DD")


def servidor(puerto=8000, raiz="."):
    A = Almacen(raiz)

    class H(BaseHTTPRequestHandler):
        def responder(self, codigo, obj):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def intentar(self, f):
            try:
                self.responder(200, f())
            except Malo as e:
                self.responder(e.codigo, {"error": str(e)})

        def do_GET(self):
            u = urlsplit(self.path)
            p = [unquote(x) for x in u.path.strip("/").split("/")]

            def f():
                if p == ["casos"]:
                    return A.resumen()
                if len(p) == 2 and p[0] == "capacidades":
                    return A.capacidades(p[1])
                if len(p) == 2 and p[0] == "ubicacion":
                    return A.ubicacion(p[1])
                if len(p) == 3 and p[0] == "datos":
                    return A.consultar(p[1], p[2], parse_qsl(u.query, keep_blank_values=True))
                raise Malo("ruta desconocida; empieza por /casos", 404)
            self.intentar(f)

        def do_POST(self):
            def f():
                crudo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path != "/experimentos":
                    raise Malo("ruta desconocida", 404)
                try:
                    return A.experimentar(json.loads(crudo))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    raise Malo("el cuerpo no es JSON") from None
            self.intentar(f)

        def log_message(self, *a):
            pass

    return ThreadingHTTPServer(("127.0.0.1", puerto), H)


if __name__ == "__main__":
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"http://127.0.0.1:{puerto}/casos")
    servidor(puerto).serve_forever()
