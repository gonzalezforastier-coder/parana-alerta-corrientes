"""Lectura de la tabla oficial de alturas de Prefectura Naval Argentina."""
import html
import re
import urllib.request

PREFECTURA = "https://contenidosweb.prefecturanaval.gob.ar/alturas/"
MESES_PNA = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
MESES_PNA.update({"ENE": 1, "ABR": 4, "AGO": 8, "DIC": 12})


def leer_prefectura():
    """Devuelve {(puerto, río): (altura, fecha, hora)} de la tabla oficial de Prefectura Naval."""
    req = urllib.request.Request(PREFECTURA, headers={"User-Agent": "Mozilla/5.0 (alerta-parana-corrientes; lectura publica)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        pagina = r.read().decode("utf-8", errors="replace")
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
