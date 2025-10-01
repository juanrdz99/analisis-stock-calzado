# -*- coding: utf-8 -*-
from __future__ import annotations
import io, pandas as pd, streamlit as st
def kpi_cards(df: pd.DataFrame):
    inv = float(df["inventario_tiendas"].fillna(0).sum())
    tr = float(df["transito"].fillna(0).sum())
    sf = float(df["stock_final"].fillna(0).sum())
    wos_prom = float(df["wos"].mean(skipna=True)) if df["wos"].notna().any() else 0.0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Inventario tiendas (un)", f"{inv:,.0f}")
    c2.metric("Tránsito (un)", f"{tr:,.0f}")
    c3.metric("Stock final (un)", f"{sf:,.0f}")
    #c4.metric("WOS promedio (sem)", f"{wos_prom:,.2f}")
def filtros_basicos(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("Filtros")
    niveles = sorted([x for x in df["tipo_surtido"].dropna().unique().tolist()])
    nivel_sel = st.multiselect("Tipo de surtido", niveles, default=niveles)
    rango_wos = st.slider("Rango WOS", 0.0, 60.0, (0.0, 60.0), step=0.5)
    mask = df["tipo_surtido"].isin(nivel_sel) & df["wos"].fillna(0).between(rango_wos[0], rango_wos[1])
    return df[mask]
def descargar_excel(df: pd.DataFrame, nombre: str = "Resultados_CALZADO.xlsx"):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as w:
        df.to_excel(w, sheet_name="Resultados", index=False)
    st.download_button("⬇️ Descargar Excel de resultados", data=buffer.getvalue(), file_name=nombre, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
