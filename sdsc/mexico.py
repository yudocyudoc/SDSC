"""CDMX, perfil experimental v1. Fuentes y supuestos en docs/mexico.md."""
from calendar import monthrange
import numpy as np

# Tacubaya 1991–2020: máxima diaria media °C, acumulado mm, días >=1 mm.
TACUBAYA = (
    (20.8, 4.8, 1.4), (23.2, 5.2, 1.7), (25.1, 9.6, 2.8),
    (26.6, 16.9, 4.7), (26.5, 45.9, 8.9), (24.9, 108.9, 13.6),
    (23.7, 133.2, 16.5), (23.8, 132.1, 16.9), (23.0, 124.4, 14.1),
    (22.5, 57.2, 8.5), (21.8, 14.7, 2.9), (21.2, 2.3, .7),
)
CARTA = dict(espresso=45, americano=50, capuchino=60, latte=65, latte_avena=80)
PESOS = (.09, .12, .33, .26, .15, .05)


def clima(rng, fecha):
    maxima, mm, dias = TACUBAYA[fecha.month-1]
    prob = dias / monthrange(fecha.year, fecha.month)[1]
    # Se agregan las trazas al volumen de días húmedos.
    lluvia = 1 + rng.gamma(1.6, (mm / dias - 1) / 1.6) if rng.random() < prob else 0.
    return round(float(lluvia), 1), round(float(rng.normal(maxima, 1.8)), 1)


def permanencias(rng, n):
    # Se conservan los puntos declarados, con interpolación en las dos colas.
    grupo = rng.choice(6, n, p=PESOS)
    minutos = [10., 15., 30., 60., 120., 180.]
    base = np.take(minutos, grupo)
    return base + (grupo >= 4) * rng.uniform(.01, 60, n)
