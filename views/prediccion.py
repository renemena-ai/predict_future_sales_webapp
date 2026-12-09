"""Vista de Predicción: una combinación o varias.

Necesita el API corriendo; la web app no carga el modelo.
"""

import streamlit as st

from components.formulario import dibujar_formulario
from components.matriz import dibujar_botones_pares, dibujar_matriz
from components.modales import modal_una, modal_varias
from core.config import API_URL
from services.api import ErrorAPI, predecir_una, predecir_varias
from services.data import etiqueta_mes, opciones_prediccion


def _mostrar_error(error: ErrorAPI) -> None:
    """Muestra el error del API con el tono que corresponde.

    Args:
        error: error traducido por el cliente del API.
    """
    if error.tipo == "validacion":
        st.warning(error.mensaje, icon=":material/rule:")
    elif error.tipo == "tiempo":
        st.warning(error.mensaje, icon=":material/schedule:")
    else:
        st.error(error.mensaje, icon=":material/cloud_off:")


def _mostrar_incoherencias(errores: list[str]) -> None:
    """Lista las combinaciones imposibles que bloquean la predicción.

    Args:
        errores: mensajes de coherencia.
    """
    st.error(
        "Corrige estas combinaciones antes de predecir:\n\n"
        + "\n".join(f"- {mensaje}" for mensaje in errores),
        icon=":material/block:",
    )


def _una_combinacion(opciones: dict) -> None:
    """Formulario y botón para predecir un par.

    Args:
        opciones: tiendas y productos disponibles.
    """
    fila, errores = dibujar_formulario(opciones)
    if errores:
        _mostrar_incoherencias(errores)
    if st.button(
        "Predecir",
        type="primary",
        disabled=bool(errores),
        icon=":material/query_stats:",
    ):
        with st.spinner("Consultando el API..."):
            try:
                respuesta = predecir_una(fila)
            except ErrorAPI as error:
                _mostrar_error(error)
                return
        modal_una(
            respuesta,
            {
                "tienda": opciones["tiendas"][fila["shop_id"]],
                "producto": opciones["productos"][
                    st.session_state["una_producto"]
                ],
                "mes": etiqueta_mes(st.session_state["una_mes"]),
            },
        )


def _varias_combinaciones(opciones: dict) -> None:
    """Matriz y botón para predecir varios pares.

    Args:
        opciones: tiendas y productos disponibles.
    """
    dibujar_botones_pares()
    filas, errores, descripcion = dibujar_matriz(opciones)
    if errores:
        _mostrar_incoherencias(errores)
    total = len(filas)
    if st.button(
        f"Predecir {total} par" + ("es" if total > 1 else ""),
        type="primary",
        disabled=bool(errores),
        icon=":material/query_stats:",
    ):
        with st.spinner("Consultando el API..."):
            try:
                resultados = predecir_varias(filas)
            except ErrorAPI as error:
                _mostrar_error(error)
                return
        modal_varias(resultados, descripcion)


def mostrar_prediccion() -> None:
    """Dibuja la sección de predicción con sus dos modos."""
    st.title("Predicción de ventas mensuales")
    st.caption(
        "Estima item_cnt_month (unidades del mes) con el modelo publicado "
        f"en el API ({API_URL})."
    )
    opciones = opciones_prediccion()
    modo = st.segmented_control(
        "Modo",
        options=["Una combinación", "Varias combinaciones"],
        default="Una combinación",
        key="modo_prediccion",
        label_visibility="collapsed",
    )
    if modo == "Varias combinaciones":
        _varias_combinaciones(opciones)
    else:
        _una_combinacion(opciones)
