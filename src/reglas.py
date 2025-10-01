# -*- coding: utf-8 -*-
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Tuple, Optional
import yaml, pandas as pd
from .utils import subir_un_nivel, bajar_un_nivel

ACCIONES_VALIDAS = [
    "ENVIAR","ENVIAR SAFE","ENVIAR LEAN","ENVIAR MEDIO","ENVIAR ALTO VOLUMEN",
    "ENVIAR TEMP","ENVIAR Y AJUSTAR BUFFER","ENVIAR, EMPUJAR Y AJUSTAR BUFFER",
    "ESPERAR","AJUSTAR BUFFER","ENVIAR Y EMPUJAR","DISTRIBUIR MINIMA",
]

@dataclass
class Umbrales:
    wos_min: float; wos_ok_low: float; wos_ok_high: float; wos_very_high: float
    stock_final_min: float; cedis_min_days: float; cedis_very_high_days: float
    repos_ratio_ok_min: float; repos_ratio_ok_max: float
    # extras para la UI
    exceso_light_extra: float = 2.0       # +semanas sobre wos_ok_high para "zona gris"
    sobre_repo_extra: float    = 0.15      # +margen sobre repos_ratio_ok_max

def cargar_config(ruta_yaml: str, overrides: dict | None = None) -> Tuple[Umbrales, Dict[str, float]]:
    with open(ruta_yaml, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    u = cfg["umbrales_base"]
    um = Umbrales(
        wos_min=u["wos_min"], wos_ok_low=u["wos_ok_low"], wos_ok_high=u["wos_ok_high"], wos_very_high=u["wos_very_high"],
        stock_final_min=u["stock_final_min"], cedis_min_days=u["cedis_min_days"], cedis_very_high_days=u["cedis_very_high_days"],
        repos_ratio_ok_min=u["repos_ratio_ok_min"], repos_ratio_ok_max=u["repos_ratio_ok_max"],
    )
    # aplicar overrides desde la UI
    if overrides:
        for k, v in overrides.items():
            if hasattr(um, k) and v is not None:
                setattr(um, k, float(v))
    return um, cfg["target_wos_por_nivel"]

def elegir_envio_nivel(nivel_actual: str, nivel_destino: Optional[str]) -> str:
    if not nivel_destino or nivel_destino == nivel_actual: return "ENVIAR"
    return f"ENVIAR {nivel_destino}"

def asignar_nota_fila(row: pd.Series, um: Umbrales, targets: Dict[str, float]) -> Tuple[str, str, str]:
    nivel_actual = row.get("tipo_surtido","SAFE")
    wos = row.get("wos", None); sf = row.get("stock_final", None)
    cedis = row.get("cobertura_cedis_dias", None); tr = row.get("transito", None)
    ventas = row.get("ventas_periodo", None); distrib = row.get("distribucion_plan", None)

    # 0) TEMP manda
    if isinstance(nivel_actual,str) and nivel_actual.upper()=="TEMP":
        return ("ENVIAR TEMP","TEMP","TEMP_TOP")

    # 1) Quiebre
    quiebre = (wos is not None and wos < um.wos_min) or (sf is not None and sf < um.stock_final_min)
    soporte = (cedis is not None and cedis >= um.cedis_min_days) or (tr is not None and tr > 0)

    if quiebre and soporte:
        nivel_destino = subir_un_nivel(nivel_actual)
        empujar_fuerte = (wos is not None and wos < 2)
        if ventas is not None and distrib is not None:
            ratio = ((tr or 0)+(distrib or 0))/max(ventas,1)
            empujar_fuerte = empujar_fuerte or (ratio < um.repos_ratio_ok_min)
        if empujar_fuerte:
            return ("ENVIAR Y EMPUJAR", nivel_destino, "SEVERE_BREAK_SUPPORT")
        return (elegir_envio_nivel(nivel_actual, nivel_destino), nivel_destino, "SEVERE_BREAK_SUPPORT")

    if quiebre and not soporte:
        nivel_destino = subir_un_nivel(nivel_actual)
        return ("AJUSTAR BUFFER", nivel_destino, "BREAK_NO_DC")

    # 2) Banda saludable
    if wos is not None and um.wos_ok_low <= wos <= um.wos_ok_high:
        if ventas and distrib is not None:
            ratio = ((tr or 0)+(distrib or 0))/max(ventas,1)
            if ratio < um.repos_ratio_ok_min:
                return (elegir_envio_nivel(nivel_actual, nivel_actual), nivel_actual, "HEALTHY_BUT_LOW_REPLEN")
            if ratio > um.repos_ratio_ok_max:
                if ratio <= um.repos_ratio_ok_max + um.sobre_repo_extra:
                    return ("DISTRIBUIR MINIMA", nivel_actual, "HEALTHY_OVER_LIGHT")
                return ("AJUSTAR BUFFER", nivel_actual, "HEALTHY_BUT_OVER_REPLEN")
        return ("ESPERAR", nivel_actual, "HEALTHY")

    # 3) Exceso leve (zona gris): preferimos DISTRIBUIR MINIMA
    if wos is not None and um.wos_ok_high < wos <= um.wos_ok_high + um.exceso_light_extra:
        return ("DISTRIBUIR MINIMA", nivel_actual, "EXCESS_LIGHT")

    # 4) Exceso moderado: bajar 1 nivel
    if wos is not None and um.wos_ok_high + um.exceso_light_extra < wos <= um.wos_very_high:
        nivel_destino = bajar_un_nivel(nivel_actual)
        return ("AJUSTAR BUFFER", nivel_destino, "EXCESS_MOD")

    # 5) Exceso severo
    if wos is not None and wos > um.wos_very_high:
        nivel_destino = bajar_un_nivel(nivel_actual)
        return ("AJUSTAR BUFFER", nivel_destino, "EXCESS_SEVERE")

    # 6) DC sobrecoberto + WOS alto
    if (cedis is not None and cedis > um.cedis_very_high_days) and (wos is not None and wos > um.wos_ok_high):
        nivel_destino = bajar_un_nivel(nivel_actual)
        return ("AJUSTAR BUFFER", nivel_destino, "CEDIS_HIGH_WOS_HIGH")

    return ("ESPERAR", nivel_actual, "DEFAULT")
