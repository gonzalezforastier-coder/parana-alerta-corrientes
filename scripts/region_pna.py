"""Lectura de la tabla oficial de alturas de Prefectura Naval Argentina."""
import html
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

PREFECTURA = "https://contenidosweb.prefecturanaval.gob.ar/alturas/"
# Copia de la tabla que sube una computadora en Argentina (el servidor de GitHub no llega a Prefectura).
COPIA = Path(__file__).resolve().parent.parent / "region" / "prefectura.html"
VIGENCIA = timedelta(hours=6)
MESES_PNA = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
MESES_PNA.update({"ENE": 1, "ABR": 4, "AGO": 8, "DIC": 12})


def _copia():
    """La copia subida desde Argentina, solo si es reciente."""
    texto = COPIA.read_text(encoding="utf-8-sig")
    m = re.match(r"<!-- capturado (\S+) -->", texto)
    if not m:
        raise ValueError("la copia de Prefectura no tiene hora de captura")
    edad = datetime.now(timezone.utc) - datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
    if edad > VIGENCIA:
        raise ValueError(f"la copia de Prefectura es vieja ({m.group(1)})")
    return texto


def _pagina():
    """Primero la web oficial; si no responde, la copia reciente."""
    req = urllib.request.Request(PREFECTURA, headers={"User-Agent": "Mozilla/5.0 (alerta-parana-corrientes; lectura publica)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", errors="replace")
    except OSError as e:
        print("[aviso] Prefectura no responde, se busca la copia:", e, file=sys.stderr)
        return _copia()


def leer_prefectura():
    """Devuelve {(puerto, río): (altura, fecha, hora)} de la tabla oficial de Prefectura Naval."""
    pagina = _pagina()
    lecturas = {}
    for fila in re.findall(r"(?is)<tr\b.*?</tr>", pagina):
        c = [html.unescape(re.sub(r"<[^>]+>", " ", x)).strip() for x in re.findall(r"(?is)<t[hd]\b[^>]*>(.*?)</t[hd]>", fila)]
        if len(c) < 6:
            continue
        m = re.match(r"(\d{1,2})/([A-Z]{3})/(\d{2})\s*-\s*(\d{2})(\d{2})", c[5])
        if not m or m.group(2) not in MESES_PNA:
            continue
        try:
            altura = float(c[2].replace(",", "."))
        except ValueError:
            continue
        fecha = f"20{m.group(3)}-{MESES_PNA[m.group(2)]:02d}-{int(m.group(1)):02d}"
        lecturas[(c[0], c[1])] = (altura, fecha, f"{m.group(4)}:{m.group(5)}")
    if not lecturas:
        raise ValueError("Prefectura no devolvió lecturas")
    return lecturas
