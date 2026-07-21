"""Módulo del Dashboard interactivo construido con Streamlit."""

import time
import numpy as np
import pandas as pd
import streamlit as st
import sys
import os
import plotly.express as px  # type: ignore
from sqlmodel import Session, select


from gamescout.models import Product, ProductType, engine

# Agregamos la raíz del proyecto al PATH de Python temporalmente
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.stats import category_stats, price_zscores, price_zscores_python  # noqa: E402


@st.cache_data
def cargar_datos() -> pd.DataFrame:
    """Carga los datos de productos y sus tipos desde la base de datos."""
    with Session(engine) as session:
        statement = select(Product, ProductType).join(ProductType)
        results = session.exec(statement).all()

    data = []
    for prod, ptype in results:
        data.append(
            {
                "product_id": prod.product_id,
                "title": prod.title,
                "price_eur": prod.price_eur,
                "type_id": ptype.id,  # Agregado para usarlo en Numba
                "type_name": ptype.name,
            }
        )

    if not data:
        return pd.DataFrame(columns=["product_id", "title", "price_eur", "type_id", "type_name"])

    return pd.DataFrame(data)


def aplicar_filtros(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica los filtros obligatorios del sidebar al DataFrame original en cascada."""
    st.sidebar.header("Filtros de Búsqueda")

    tipos_disponibles = df["type_name"].unique().tolist()
    tipos_sel: list[str] = st.sidebar.multiselect("Tipos de Producto", options=tipos_disponibles)

    min_precio = float(df["price_eur"].min())
    max_precio = float(df["price_eur"].max())
    rango_precio = st.sidebar.slider(
        "Rango de Precio (€)",
        min_value=min_precio,
        max_value=max_precio,
        value=(min_precio, max_precio),
    )

    texto_busqueda = st.sidebar.text_input("Buscar por título").strip().lower()

    df_filtrado = df.copy()

    if tipos_sel:
        df_filtrado = df_filtrado[df_filtrado["type_name"].isin(tipos_sel)]

    df_filtrado = df_filtrado[
        (df_filtrado["price_eur"] >= rango_precio[0])
        & (df_filtrado["price_eur"] <= rango_precio[1])
    ]

    if texto_busqueda:
        df_filtrado = df_filtrado[
            df_filtrado["title"].str.lower().str.contains(texto_busqueda, na=False)
        ]

    return df_filtrado


def main() -> None:
    """Función principal para renderizar el Dashboard con Streamlit."""
    st.set_page_config(page_title="GameScout Dashboard", layout="wide")
    st.title("GameScout: Dashboard Interactivo")

    try:
        df = cargar_datos()
    except Exception as e:
        st.error(f"Error al conectar con la base de datos: {e}")
        return

    if df.empty:
        st.warning("La base de datos está vacía.")
        return

    df_filtrado = aplicar_filtros(df)

    if df_filtrado.empty:
        st.warning("No hay productos que coincidan con los filtros actuales.")
        return

    # Preparar arreglos contiguos requeridos por Numba
    precios_arr = np.ascontiguousarray(df_filtrado["price_eur"].to_numpy(np.float64))
    tipos_arr = np.ascontiguousarray(df_filtrado["type_id"].to_numpy(np.int64))

    # --- 1. Tabla Resumen por Categoría (Numba category_stats) ---
    st.header("1. Resumen de Mercado por Categoría")
    # Llamamos a Numba
    t_ids, t_counts, t_mins, t_maxs, t_means, t_stds = category_stats(precios_arr, tipos_arr)

    # Reconstruimos la data integrando el nombre en vez del ID de tipo
    # Para ello, usamos un diccionario de mapeo obtenido del DF original
    mapa_tipos = df.drop_duplicates("type_id").set_index("type_id")["type_name"].to_dict()

    df_stats = pd.DataFrame(
        {
            "Categoría": [mapa_tipos.get(tid, f"ID {tid}") for tid in t_ids],
            "Cantidad": t_counts,
            "Precio Mínimo": t_mins,
            "Precio Máximo": t_maxs,
            "Promedio": t_means,
            "Desviación Estándar": t_stds,
        }
    )
    st.dataframe(
        df_stats,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Precio Mínimo": st.column_config.NumberColumn(format="€%.2f"),
            "Precio Máximo": st.column_config.NumberColumn(format="€%.2f"),
            "Promedio": st.column_config.NumberColumn(format="€%.2f"),
            "Desviación Estándar": st.column_config.NumberColumn(format="€%.2f"),
        },
    )

    # --- 2. Outliers / Ofertas (Numba price_zscores) ---
    st.header("2. Outliers y Ofertas (Análisis de Z-Score)")
    umbral = st.slider("Umbral Z-Score", min_value=1.0, max_value=4.0, value=2.0)

    # Calculamos los z-scores y los insertamos al DF
    z_scores = price_zscores(precios_arr, tipos_arr)
    df_filtrado["z_score"] = z_scores

    df_outliers = df_filtrado[df_filtrado["z_score"].abs() > umbral]
    if df_outliers.empty:
        st.info("No se encontraron outliers con el umbral actual.")
    else:
        st.dataframe(
            df_outliers[["product_id", "title", "type_name", "price_eur", "z_score"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "price_eur": st.column_config.NumberColumn("Precio", format="€%.2f"),
                "z_score": st.column_config.NumberColumn("Z-Score", format="%.2f"),
            },
        )

    # --- Visualizaciones Base Requeridas ---
    st.header("3. Análisis Visual")
    col_izq, col_der = st.columns(2)
    with col_izq:
        top_10 = df_filtrado.nlargest(10, "price_eur").sort_values("price_eur")
        fig_top = px.bar(
            top_10, x="price_eur", y="title", orientation="h", title="Top 10 Más Caros"
        )
        st.plotly_chart(fig_top, use_container_width=True)

    with col_der:
        fig_hist = px.histogram(df_filtrado, x="price_eur", title="Distribución de Precios")
        st.plotly_chart(fig_hist, use_container_width=True)

    # --- 4. Benchmark en Vivo: Numba vs Python ---
    st.header("4. Benchmark Computacional")
    st.markdown(
        "**Nota:** El primer llamado (warm-up) de Numba ha sido descartado "
        "para medir estrictamente el tiempo de ejecución compilado."
    )

    # Warm-up (Compilación silenciosa en segundo plano)
    _ = price_zscores(precios_arr, tipos_arr)

    # Medición de Numba
    t0 = time.perf_counter()
    price_zscores(precios_arr, tipos_arr)
    t_numba = time.perf_counter() - t0

    # Medición de Python Puro
    t0 = time.perf_counter()
    price_zscores_python(precios_arr, tipos_arr)
    t_python = time.perf_counter() - t0

    col_b1, col_b2, col_b3 = st.columns(3)
    col_b1.metric("Tiempo Numba (@njit)", f"{t_numba:.6f} s")
    col_b2.metric("Tiempo Python (Puro)", f"{t_python:.6f} s")

    aceleracion = t_python / t_numba if t_numba > 0 else 0
    col_b3.metric("Aceleración", f"{aceleracion:.1f}x")


if __name__ == "__main__":
    main()
