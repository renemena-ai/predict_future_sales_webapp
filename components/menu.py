"""Menú de la barra lateral: una tarjeta por sección."""

import streamlit as st

from core.config import MENU, SUBTITULO_APP, TITULO_APP


def _seleccionar(clave: str) -> None:
    """Guarda la sección elegida en el estado de la sesión.

    Args:
        clave: identificador de la sección.
    """
    st.session_state["seccion"] = clave


def dibujar_menu() -> str:
    """Dibuja las tarjetas del menú y devuelve la sección activa.

    Returns:
        Clave de la sección activa (``dashboard`` o ``prediccion``).
    """
    activa = st.session_state.setdefault("seccion", MENU[0]["clave"])
    with st.sidebar:
        st.markdown(f"### {TITULO_APP}")
        st.caption(SUBTITULO_APP)
        for opcion in MENU:
            es_activa = opcion["clave"] == activa
            with st.container(border=True):
                st.markdown(f"**{opcion['icono']} {opcion['nombre']}**")
                st.caption(opcion["descripcion"])
                st.button(
                    "Sección actual" if es_activa else "Abrir",
                    key=f"menu_{opcion['clave']}",
                    type="primary" if es_activa else "secondary",
                    width="stretch",
                    on_click=_seleccionar,
                    args=(opcion["clave"],),
                )
    return st.session_state["seccion"]
