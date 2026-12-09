"""Ventanas modales con los resultados de la predicción."""

import pandas as pd
import streamlit as st

from services.api import formatear_fecha


@st.dialog("Resultado de la predicción")
def modal_una(respuesta: dict, descripcion: dict[str, str]) -> None:
    """Muestra la predicción de una combinación.

    Args:
        respuesta: JSON de /predict_one_row.
        descripcion: tienda, producto y mes elegidos.
    """
    st.markdown(
        f"**Tienda:** {descripcion['tienda']}  \n"
        f"**Producto:** {descripcion['producto']}  \n"
        f"**Mes:** {descripcion['mes']}"
    )
    st.metric(
        "Ventas estimadas del mes",
        f"{respuesta['item_cnt_month']:,.2f} unidades",
        border=True,
    )
    st.markdown(
        f"**Fecha y hora de la solicitud:** "
        f"{formatear_fecha(respuesta['timestamp'])}"
    )
    st.markdown("**UUID de la solicitud:**")
    st.code(respuesta["uuid"], language=None)


@st.dialog("Resultados de la predicción", width="large")
def modal_varias(
    resultados: list[dict], descripcion: dict[int, dict[str, str]]
) -> None:
    """Muestra la tabla de resultados de varios pares.

    Args:
        resultados: JSON de /predict_multiple_rows (uno por par).
        descripcion: tienda, producto y mes de cada par.
    """
    tabla = pd.DataFrame(
        [
            {
                "Par": f"Par {indice + 1}",
                "Tienda": descripcion[indice]["tienda"],
                "Producto": descripcion[indice]["producto"],
                "Mes": descripcion[indice]["mes"],
                "Predicción (unidades)": resultado["item_cnt_month"],
                "Fecha": formatear_fecha(resultado["timestamp"]),
                "UUID": resultado["uuid"],
                "Error": resultado.get("error") or "",
            }
            for indice, resultado in enumerate(resultados)
        ]
    )
    if not tabla["Error"].any():
        tabla = tabla.drop(columns="Error")
    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        column_config={
            "Predicción (unidades)": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Producto": st.column_config.TextColumn(width="medium"),
        },
    )
    validas = [
        r["item_cnt_month"]
        for r in resultados
        if r["item_cnt_month"] is not None
    ]
    if validas:
        st.caption(
            f"Total estimado de los {len(validas)} pares: "
            f"{sum(validas):,.2f} unidades."
        )
