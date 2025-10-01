# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Dict, List, Tuple
import pandas as pd, yaml
from .utils import normalizar_texto, limpiar_numero
def _resolver_hoja_stock(xls: pd.ExcelFile) -> str:
    sheets = xls.sheet_names
    target = None
    for sh in sheets:
        if normalizar_texto(sh) == "stock": target = sh; break
    if target is None:
        for sh in sheets:
            if "stock" in normalizar_texto(sh): target = sh; break
    if target is None: target = sheets[0]
    return target
def _mapear_columnas(df: pd.DataFrame, columnas_alias: Dict[str, List[str]]) -> Dict[str, str]:
    orig = list(df.columns); norm = [normalizar_texto(c) for c in orig]; mapa = {}
    for estandar, aliases in columnas_alias.items():
        enc = None
        for alias in aliases:
            a = normalizar_texto(alias)
            for oc, nc in zip(orig, norm):
                if nc == a: enc = oc; break
            if enc: break
        if not enc:
            for alias in aliases:
                a = normalizar_texto(alias)
                for oc, nc in zip(orig, norm):
                    if a in nc: enc = oc; break
                if enc: break
        if enc: mapa[estandar] = enc
    return mapa
def leer_y_normalizar_excel(ruta_excel: str, ruta_yaml_config: str) -> Tuple[pd.DataFrame, Dict[str,str], str]:
    with open(ruta_yaml_config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    xls = pd.ExcelFile(ruta_excel)
    hoja = _resolver_hoja_stock(xls)
    df = pd.read_excel(ruta_excel, sheet_name=hoja, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    mapa = _mapear_columnas(df, cfg["columnas_alias"])
    cols_std = ["sku","division","tipo_surtido","inventario_tiendas","transito","stock_final","wos","buffer","cobertura_cedis_dias","ventas_periodo","distribucion_plan"]
    out = pd.DataFrame()
    for c in cols_std: out[c] = df[mapa[c]] if c in mapa else None
    for n in ["inventario_tiendas","transito","stock_final","wos","buffer","cobertura_cedis_dias","ventas_periodo","distribucion_plan"]:
        out[n] = out[n].map(limpiar_numero)
    def _norm_surtido(x):
        t = normalizar_texto(x)
        if "alto" in t and "volumen" in t: return "ALTO VOLUMEN"
        if "medio" in t: return "MEDIO"
        if "lean" in t: return "LEAN"
        if "safe" in t: return "SAFE"
        if "temp" in t: return "TEMP"
        return str(x) if x is not None else ""
    out["tipo_surtido"] = out["tipo_surtido"].map(_norm_surtido)
    def _division_a_bu(x):
        t = normalizar_texto(x).upper()
        if "W-SHO" in t or "SHO" in t or "SHOE" in t: return "CALZADO"
        if "W-ACC" in t or "ACC" in t: return "ACCES"
        if "W-CLO" in t or "CLO" in t: return "ROPA"
        return "CALZADO"
    out["bu"] = df[mapa["division"]].map(_division_a_bu) if "division" in mapa else "CALZADO"
    return out, mapa, hoja
