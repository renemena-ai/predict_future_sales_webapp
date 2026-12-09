"""Tabla desplegable con el detalle de los datos filtrados."""

import pandas as pd
import streamlit as st

from core.config import COLUMNAS_ES


def dibujar_tabla(tabla: pd.DataFrame) -> None:
    """Muestra el detalle filtrado dentro de un expander.

    Args:
        tabla: salida de ``tabla_detalle``.
    """
    with st.expander(f"Ver datos filtrados ({len(tabla):,} filas)"):
        st.dataframe(
            tabla.rename(columns=COLUMNAS_ES),
            hide_index=True,
            width="stretch",
            column_config={
                COLUMNAS_ES["unidades"]: st.column_config.NumberColumn(
                    format="%.0f"
                ),
                COLUMNAS_ES["ingresos"]: st.column_config.NumberColumn(
                    format="%.0f"
                ),
            },
        )
