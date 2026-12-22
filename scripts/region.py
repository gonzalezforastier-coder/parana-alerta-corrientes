#!/usr/bin/env python3
"""Actualiza region/datos.json con la última lectura de cada puerto. No inventa: si falla, conserva y marca."""
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from actualizar import a_texto, descargar, leer_copernicus

ARCHIVO = Path(__file__).resolve().parent.parent / "region" / "datos.json"

d = json.loads(ARCHIVO.read_text(encoding="utf-8"))
for p in d["puertos"]:
    try:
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
