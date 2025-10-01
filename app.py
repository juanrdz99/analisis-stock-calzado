# -*- coding: utf-8 -*-
from __future__ import annotations
import os, pandas as pd, streamlit as st, altair as alt, yaml
from src.ingesta import leer_y_normalizar_excel
from src.procesamiento import calcular_metricas, aplicar_reglas
from src.ui import kpi_cards, filtros_basicos, descargar_excel

RUTA_CONFIG = "config/calzado_umbrales.yaml"

st.set_page_config(page_title="Análisis de Stock – CALZADO", page_icon="👟", layout="wide")
st.title("👟 Análisis de Stock – CALZADO")
st.caption("Hoja: **Stock** | Encabezado en **fila 2** (header=1)")

# --- Barra lateral ---
with st.sidebar:
    st.header("1) Cargar archivo Excel")
    archivo = st.file_uploader("Sube el análisis de stock (XLSX). Se usará solo la hoja 'Stock'.", type=["xlsx"])
    st.markdown("---")
    st.header("Parámetros / Umbrales")

    # Leemos defaults del YAML
    with open(RUTA_CONFIG, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    u = cfg["umbrales_base"]

    # Controles
    wos_min            = st.number_input("WOS mínimo (riesgo)", value=float(u["wos_min"]), step=0.5, min_value=0.0)
    wos_ok_low         = st.number_input("WOS saludable - límite inferior", value=float(u["wos_ok_low"]), step=0.5, min_value=0.0)
    wos_ok_high        = st.number_input("WOS saludable - límite superior", value=float(u["wos_ok_high"]), step=0.5, min_value=0.0)
    exceso_light_extra = st.number_input("Zona gris exceso (+sem sobre WOS alto)", value=2.0, step=0.5, min_value=0.0)
    wos_very_high      = st.number_input("WOS exceso severo", value=float(u["wos_very_high"]), step=0.5, min_value=0.0)

    stock_final_min    = st.number_input("Stock Final mínimo (un)", value=float(u["stock_final_min"]), step=1.0, min_value=0.0)
    cedis_min_days     = st.number_input("Cobertura CEDIS mínima (días)", value=float(u["cedis_min_days"]), step=1.0, min_value=0.0)
    cedis_very_high    = st.number_input("Cobertura CEDIS muy alta (días)", value=float(u["cedis_very_high_days"]), step=1.0, min_value=0.0)

    repos_ratio_min    = st.number_input("Reposición / Ventas - mínimo", value=float(u["repos_ratio_ok_min"]), step=0.05, min_value=0.0)
    repos_ratio_max    = st.number_input("Reposición / Ventas - máximo", value=float(u["repos_ratio_ok_max"]), step=0.05, min_value=0.0)
    sobre_repo_extra   = st.number_input("Margen sobre-reposición leve (+)", value=0.15, step=0.05, min_value=0.0)

    overrides = dict(
        wos_min=wos_min, wos_ok_low=wos_ok_low, wos_ok_high=wos_ok_high, wos_very_high=wos_very_high,
        stock_final_min=stock_final_min, cedis_min_days=cedis_min_days, cedis_very_high_days=cedis_very_high,
        repos_ratio_ok_min=repos_ratio_min, repos_ratio_ok_max=repos_ratio_max,
        exceso_light_extra=exceso_light_extra, sobre_repo_extra=sobre_repo_extra
    )

if archivo is None:
    st.info("Sube un Excel para comenzar. Se procesará únicamente la hoja 'Stock' con encabezado en la fila 2.")
    st.stop()

# --- Pipeline ---
ruta_tmp = os.path.join(os.getcwd(), archivo.name)
with open(ruta_tmp, "wb") as f: f.write(archivo.read())

df_std, colmap, hoja = leer_y_normalizar_excel(ruta_tmp, RUTA_CONFIG)
st.success(f"Archivo cargado. Hoja usada: **{hoja}**")

with st.expander("Ver mapeo de columnas detectado", expanded=False):
    st.dataframe(pd.DataFrame({"campo_estandar": list(colmap.keys()), "columna_original": [colmap[k] for k in colmap]}))

kpi_cards(df_std)

# Detectar el alias de ventas para mensajes (no afecta cálculo)
nombre_col_ventas_detectada = colmap.get("ventas_periodo", None)

df_metrics = calcular_metricas(df_std, nombre_col_ventas_detectada)
df_result  = aplicar_reglas(df_metrics, RUTA_CONFIG, overrides)

# --- UI de resultados ---
df_filtrado = filtros_basicos(df_result)
st.subheader("Resultados (muestra)")
st.dataframe(df_filtrado.head(100), use_container_width=True)

st.subheader("Distribución de notas")
conteo = df_result['nota_sugerida'].value_counts().reset_index()
conteo.columns = ['nota','conteo']
chart = alt.Chart(conteo).mark_bar().encode(
    x=alt.X('nota:N', sort='-y', axis=alt.Axis(labelAngle=0, labelLimit=280, title=None)),
    y=alt.Y('conteo:Q', title='Registros')
).properties(height=320, width='container')
st.altair_chart(chart, use_container_width=True)

descargar_excel(df_result)
st.caption("Proyecto CALZADO")
