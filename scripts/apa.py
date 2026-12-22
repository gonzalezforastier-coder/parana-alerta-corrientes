#!/usr/bin/env python3
"""Copia (una sola vez) la zonificación de riesgo por crecidas de la APA Chaco (Res. 303/17) y la aliviana."""
import json
from pathlib import Path

from actualizar import descargar

URL = "https://mapas.apachaco.gob.ar/data/riesgo_hidrico/res_303_2017.geojson"
SALIDA = Path(__file__).resolve().parent.parent / "region" / "zonas-apa.geojson"
TOL = 0.00004  # grados, unos 4 m


def simplificar(p):
    """Douglas-Peucker sin recursión."""
    if len(p) < 5:
        return p
    usar, pila = {0, len(p) - 1}, [(0, len(p) - 1)]
    while pila:
        a, b = pila.pop()
        (x1, y1), (x2, y2) = p[a][:2], p[b][:2]
        dx, dy = x2 - x1, y2 - y1
        largo = dx * dx + dy * dy
        mayor, cual = 0, None
        for i in range(a + 1, b):
            x, y = p[i][:2]
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / largo)) if largo else 0
            d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
            if d > mayor:
                mayor, cual = d, i
        if cual is not None and mayor > TOL * TOL:
            usar.add(cual)
            pila += [(a, cual), (cual, b)]
    return [p[i] for i in sorted(usar)]


def anillo(r):
    s = simplificar(r)
    return [[round(x, 5), round(y, 5)] for x, y, *_ in (s if len(s) >= 4 else r)]


if not SALIDA.exists():
    g = json.loads(descargar(URL))
    salida = []
    for f in g["features"]:
        geo = f["geometry"]
        polis = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        x, y = polis[0][0][0][:2]
        assert -61 < x < -57 and -29 < y < -26, "coordenadas fuera del Gran Resistencia"
        salida.append({"type": "Feature", "properties": {"z": f["properties"]["CLASS"]},
                       "geometry": {"type": "MultiPolygon", "coordinates": [[anillo(r) for r in p] for p in polis]}})
    SALIDA.write_text(json.dumps({"type": "FeatureCollection", "features": salida}, separators=(",", ":")), encoding="utf-8")
    print("Zonas APA guardadas:", len(salida))
