# -*- coding: utf-8 -*-
from __future__ import annotations
import re, unicodedata
NIVELES_ORDEN = ["SAFE", "LEAN", "MEDIO", "ALTO VOLUMEN", "TEMP"]
def normalizar_texto(s: object) -> str:
    if s is None: return ""
    t = str(s)
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t
def limpiar_numero(x: object) -> float | None:
    if x is None: return None
    import re
    s = str(x)
    s = re.sub(r"[^0-9\-\.,]", "", s).replace(",", "")
    parts = s.split(".")
    if len(parts) > 2: s = "".join(parts[:-1]) + "." + parts[-1]
    try: return float(s)
    except: return None
def subir_un_nivel(nivel_actual: str) -> str:
    if not nivel_actual: return "SAFE"
    try: idx = NIVELES_ORDEN.index(nivel_actual)
    except ValueError: return nivel_actual
    if nivel_actual == "TEMP": return "TEMP"
    return NIVELES_ORDEN[min(idx+1, len(NIVELES_ORDEN)-1)]
def bajar_un_nivel(nivel_actual: str) -> str:
    if not nivel_actual: return "SAFE"
    try: idx = NIVELES_ORDEN.index(nivel_actual)
    except ValueError: return nivel_actual
    if nivel_actual == "SAFE": return "SAFE"
    if nivel_actual == "TEMP": return "ALTO VOLUMEN"
    return NIVELES_ORDEN[max(idx-1, 0)]
