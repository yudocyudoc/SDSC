"""Parámetros de conducta: referencia histórica y alternativas de sensibilidad.

Ningún valor numérico de esta tabla ha sido estimado con datos de cafeterías CDMX.
Los escenarios son hipótesis deliberadas, no muestras de una distribución empírica.
"""
from math import isfinite

# nombre: (referencia histórica, mínimo, máximo de seguridad)
ESPEC = {
    "paciencia_mediana_min": (7.5, .01, 120.),
    "paciencia_sigma_log": (.4, 0., 2.),
    "paciencia_oficina": (.85, .01, 5.),
    "paciencia_otros": (1.15, .01, 5.),
    "variacion_visita_sigma_log": (.25, 0., 2.),
    "umbral_puerta": (.8, .01, 5.),
    "umbral_abandono": (1., .01, 5.),
    "puerta_caja_s": (55., 0., 600.),
    "puerta_ajusta_cajeros": (1., 0., 1.),
    "puerta_barra_s": (45., 0., 600.),
    "memoria_inicial_min": (3.5, 0., 120.),
    "actualiza_memoria": (.3, 0., 1.),
    "peso_espera": (1.1, 0., 10.),
    "peso_habito": (3.4, 0., 10.),
    "peso_calidad": (2., 0., 10.),
    "olvido_habito_diario": (.012, 0., 1/3),
    "aprende_habito_bueno": (.13, 0., 1.),
    "retiene_habito_malo": (.72, 0., 1.),
    "actualiza_calidad": (.25, 0., 1.),
    "peso_boca_relativo": (1., 0., 1.),
}
# Valores deliberadamente contrastantes para pruebas de correspondencia.
# Cada eje puede cruzarse con los demás sin alterar la identidad aleatoria.
ESCENARIOS = {
    "historico": {},
    "sin_retorno_operativo": {"peso_espera": 0., "peso_habito": 0., "peso_calidad": 0.},
    "retorno_debil": {"peso_espera": .55, "peso_habito": 1.7, "retiene_habito_malo": .9},
    "retorno_fuerte": {"peso_espera": 2.2, "peso_habito": 3.4, "retiene_habito_malo": .5},
    "paciencia_corta": {"paciencia_mediana_min": 4.},
    "paciencia_larga": {"paciencia_mediana_min": 12.},
    "puerta_visible": {"puerta_caja_s": 80., "puerta_barra_s": 0., "puerta_ajusta_cajeros": 0.},
    "puerta_informada": {"puerta_caja_s": 55., "puerta_barra_s": 80.},
    "memoria_lenta": {"actualiza_memoria": .1, "olvido_habito_diario": .004},
    "memoria_rapida": {"actualiza_memoria": .6, "olvido_habito_diario": .03},
}

def parametros(cfg):
    overrides = cfg.get("clientela", {})
    if not isinstance(overrides, dict):
        raise ValueError("clientela debe ser un objeto")
    desconocidos = set(overrides) - set(ESPEC)
    if desconocidos:
        raise ValueError(f"Parámetro de clientela desconocido: {sorted(desconocidos)}")
    p = {k: overrides.get(k, defecto) for k, (defecto, _, _) in ESPEC.items()}
    for k, x in p.items():
        _, lo, hi = ESPEC[k]
        if type(x) not in (int, float) or not isfinite(x) or not lo <= x <= hi:
            raise ValueError(f"Parámetro de clientela inválido: {k}")
    return p

def variante(cfg, *escenarios):
    """Copia de configuración; rechaza escenarios con parámetros contradictorios."""
    from copy import deepcopy
    c = deepcopy(cfg)
    ajustes = dict(c.get("clientela", {}))
    vistos = {}
    for escenario in escenarios:
        for k, v in ESCENARIOS[escenario].items():
            if k in vistos and vistos[k] != v:
                raise ValueError(f"Escenarios incompatibles: {k}")
            vistos[k] = v
    ajustes.update(vistos)
    c["clientela"] = ajustes
    parametros(c)
    return c
