# -*- coding: utf-8 -*-
from __future__ import annotations
import pandas as pd
from typing import Dict
from .reglas import cargar_config, asignar_nota_fila

def calcular_metricas(df: pd.DataFrame, nombre_col_ventas_detectada: str | None) -> pd.DataFrame:
    """
    Agrega métricas derivadas.
    - ventas: se usa tal cual viene en el archivo (columna 'Venta' / 'Pzas Venta', etc.)
    - repos_ratio: (transito + distribucion_plan) / ventas
    - wos_post: (inventario + transito + distribucion_plan) / ventas
    - WOS (CORREGIDO): inventario_tiendas / ventas
    """
    out = df.copy()

    # usamos la columna de ventas del archivo (no inferimos semanas)
    out["ventas"] = out["ventas_periodo"]

    # reposición relativa vs ventas
    if out["ventas"].notna().any() and out["distribucion_plan"].notna().any():
        out["repos_ratio"] = (
            out[["transito", "distribucion_plan"]].fillna(0).sum(axis=1)
            / out["ventas"].replace({0: 1})
        )
    else:
        out["repos_ratio"] = None

    # WOS post-envío si hay plan
    if out["ventas"].notna().any() and out["distribucion_plan"].notna().any():
        out["wos_post"] = (
            out[["inventario_tiendas", "transito", "distribucion_plan"]].fillna(0).sum(axis=1)
            / out["ventas"].replace({0: 1})
        )
    else:
        out["wos_post"] = None

    # *** CORRECCIÓN: WOS = inventario_tiendas / ventas ***
    if out["ventas"].notna().any():
        out["wos_origen"] = out.get("wos")   # guardamos el original para auditoría
        out["wos"] = (
            out["inventario_tiendas"] / out["ventas"].replace({0: 1})
        ).where(out["ventas"].notna(), out["wos"])

    return out

def aplicar_reglas(df_std: pd.DataFrame, ruta_yaml_config: str, overrides: dict | None = None) -> pd.DataFrame:
    """
    Aplica el motor de reglas fila a fila y devuelve:
    - nota_sugerida, nivel_destino, regla_disparada
    Permite pasar 'overrides' para ajustar umbrales en tiempo de ejecución.
    """
    um, targets = cargar_config(ruta_yaml_config, overrides)
    res = df_std.apply(lambda r: asignar_nota_fila(r, um, targets), axis=1, result_type="expand")
    res.columns = ["nota_sugerida", "nivel_destino", "regla_disparada"]
    return pd.concat([df_std, res], axis=1)
