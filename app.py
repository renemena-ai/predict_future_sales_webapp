"""Entrada de la web app: configuración de página, menú y vista activa.

Ejecutar con: streamlit run app.py
"""

import streamlit as st

from components.menu import dibujar_menu
from core.config import TITULO_APP
from views.dashboard import mostrar_dashboard
from views.prediccion import mostrar_prediccion

st.set_page_config(
    page_title=TITULO_APP,
    page_icon=":material/storefront:",
    layout="wide",
)

VISTAS = {
    "dashboard": mostrar_dashboard,
    "prediccion": mostrar_prediccion,
}

VISTAS[dibujar_menu()]()
