#!/usr/bin/env python3
"""Actualiza region/datos.json con la última lectura de cada puerto. No inventa: si falla, conserva y marca."""
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from actualizar import a_texto, descargar, leer_copernicus

ARCHIVO = Path(__file__).resolve().parent.parent / "region" / "datos.json"

API = "https://alerta.ina.gob.ar/a5/obs/puntual/series/{}/observaciones?timestart={}&timeend={}&format=csvless&no_id=true"


def leer_ina(serie):
    """Devuelve {fecha: altura} de los últimos 10 días, según la base pública del INA."""
    hoy = datetime.now(timezone.utc).date()
    texto = descargar(API.format(serie, hoy - timedelta(days=10), hoy + timedelta(days=2)))
    h = {}
    for linea in texto.strip().splitlines():
        c = linea.split(",")
        if len(c) >= 3 and c[0][:2] == "20":
            h[c[0][:10]] = float(c[2])
    if not h:
        raise ValueError("el INA no devolvió lecturas")
    return dict(sorted(h.items()))


d = json.loads(ARCHIVO.read_text(encoding="utf-8"))
for p in d["puertos"]:
    try:
        if p.get("origen") == "ina":
            h = leer_ina(p["serie"])
            fechas = list(h)
            # Prefectura suele publicar la lectura del día antes que la base del INA: se usa la más nueva.
            try:
                altura, fecha, _ = leer_copernicus(a_texto(descargar("https://copernicus.com.ar/rio/" + p["slug"])))
                dias = (date.fromisoformat(fecha) - date.fromisoformat(fechas[-1])).days
                if dias > 0 and abs(altura - h[fechas[-1]]) <= 1.0 * dias:
                    h[fecha] = altura
                    fechas.append(fecha)
                elif p["fecha"] > fechas[-1] and p["fecha"] in p.get("historial", {}):
                    h[p["fecha"]] = p["historial"][p["fecha"]]
                    fechas.append(p["fecha"])
            except Exception as e:  # noqa: BLE001
                print("[aviso] sin lectura del día para", p["slug"], e, file=sys.stderr)
                if p["fecha"] > fechas[-1] and p["fecha"] in p.get("historial", {}):
                    h[p["fecha"]] = p["historial"][p["fecha"]]
                    fechas.append(p["fecha"])
            p.update(altura=h[fechas[-1]], fecha=fechas[-1], anterior=h[fechas[-2]] if len(fechas) > 1 else None,
                     historial=h, error=False)
            print("[ok]", p["slug"], p["altura"], p["fecha"])
            continue
        altura, fecha, _ = leer_copernicus(a_texto(descargar("https://copernicus.com.ar/rio/" + p["slug"])))
        dias = (date.fromisoformat(fecha) - date.fromisoformat(p["fecha"])).days
        if dias < 0 or abs(altura - p["altura"]) > 1.0 * max(dias, 1):
            raise ValueError(f"lectura dudosa: {altura} el {fecha}")
        if altura != p["altura"]:
            p["anterior"] = p["altura"]
        p.update(altura=altura, fecha=fecha, error=False)
        h = p.setdefault("historial", {})
        h[fecha] = altura
        p["historial"] = dict(sorted(h.items())[-10:])
        print("[ok]", p["slug"], altura, fecha)
    except Exception as e:  # noqa: BLE001
        p["error"] = True
        print("[falla]", p["slug"], e, file=sys.stderr)
d["consultado"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
ARCHIVO.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
