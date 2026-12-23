"""Genera una reproducción autónoma de cinco jornadas públicas."""
from collections import defaultdict
from pathlib import Path
import json
from .mundo import simular


def jornada(nombre):
    c = json.loads(Path('casos/barrio-pagos.json').read_text(encoding='utf8'))
    c.update(fin=c['inicio'], traza_visor=True)
    if nombre == 'Alta demanda':
        c['cambios'] = [dict(tipo='calle',desde=c['inicio'],captacion=7.5)]
    if nombre == 'Caja lenta':
        c['cambios'] = [dict(tipo='local',desde=c['inicio'],demora_caja=3.3)]
    if nombre == 'Delivery':
        c['cambios'] = [dict(tipo='local',desde=c['inicio'],delivery=.30)]
    # Aplicar el cambio de ritmo sólo en el día observado.
    class Barra:
        def abrir(self, fecha, turnos):
            for t in turnos:
                if t['puesto']=='barra':
                    t['ritmo'] *= 3.6

        def cerrar(self, *args):
            pass
    r = simular(c, entorno=Barra() if nombre=='Barra lenta' else None)
    items, medios = defaultdict(list), defaultdict(list)
    for _,tk,_,art,precio,*_ in r['lineas']:
        items[tk].append((art,precio))
    for x in r['movimientos']:
        if x['evento']=='cobro':
            medios[x['ticket_id']].append(x['medio'])
    grupos=[]
    for v in r['visitas']:
        tk=v['ticket']
        salida=v['salida']
        fin = v['entrega'] or v['llega']
        if v['resultado']=='abandono':
            fin+=v['espera_min']*60
        def ts(t):
            return round(t,2) if t is not None else None
        grupos.append([ts(v['llega']),ts(v['atiende']),ts(v['paga']),ts(v.get('inicio_barra')),
                       ts(fin),ts(salida),v['mesa'],v['grupo'],v['resultado'],v['canal'],
                       sum(p for a,p in items[tk]),round(v.get('cafe_g',0),5),
                       [a for a,p in items[tk]],medios[tk]])
    assert abs(sum(x[11] for x in grupos)-sum(x[4] for x in r['inventario'] if x[1]=='cafe_g'))<.01
    assert sum(x[10] for x in grupos)==r['gestion'][0]['ventas']
    return sorted(grupos,key=lambda x:x[0])


def construir():
    datos={k:jornada(k) for k in ('Habitual','Alta demanda','Caja lenta','Barra lenta','Delivery')}
    return json.dumps(datos,separators=(',',':'),ensure_ascii=False)


if __name__=='__main__':
    plantilla=Path('visor/plantilla.html').read_text(encoding='utf8')
    Path('visor/index.html').write_text(plantilla.replace('/*DATOS*/',construir()),encoding='utf8')
