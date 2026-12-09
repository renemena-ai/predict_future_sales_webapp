"""Filtros del Dashboard en una fila horizontal."""

import pandas as pd
import streamlit as st

from core.config import ULTIMO_MES_HISTORIA
from services.data import etiqueta_mes


def dibujar_filtros(
    tiendas: pd.DataFrame, categorias: pd.DataFrame
) -> tuple[list[int], list[int], tuple[int, int]]:
    """Dibuja los filtros de tienda, categoría y rango de meses.

    Args:
        tiendas: catálogo de tiendas con ``shop_id`` y ``etiqueta``.
        categorias: catálogo de categorías con ``item_category_id`` y
            ``etiqueta``.

    Returns:
        IDs de tienda, IDs de categoría y el rango de meses elegido.
        Las listas vacías significan "todas".
    """
    nombre_tienda = tiendas.set_index("shop_id")["etiqueta"].to_dict()
    nombre_categoria = categorias.set_index("item_category_id")[
        "etiqueta"
    ].to_dict()

    col_tienda, col_categoria, col_fechas = st.columns([1.2, 1.2, 1])
    seleccion_tiendas = col_tienda.multiselect(
        "Tiendas",
        options=list(nombre_tienda),
        format_func=nombre_tienda.get,
        placeholder="Todas las tiendas",
        key="filtro_tiendas",
    )
    seleccion_categorias = col_categoria.multiselect(
        "Categorías de producto",
        options=list(nombre_categoria),
        format_func=nombre_categoria.get,
        placeholder="Todas las categorías",
        key="filtro_categorias",
    )
    rango = col_fechas.select_slider(
        "Rango de meses",
        options=list(range(ULTIMO_MES_HISTORIA + 1)),
        value=(0, ULTIMO_MES_HISTORIA),
        format_func=etiqueta_mes,
        key="filtro_meses",
    )
    return seleccion_tiendas, seleccion_categorias, tuple(rango)


def hay_filtros(
    tiendas: list[int], categorias: list[int], meses: tuple[int, int]
) -> bool:
    """Indica si el usuario aplicó algún filtro.

    Args:
        tiendas: tiendas seleccionadas.
        categorias: categorías seleccionadas.
        meses: rango de meses seleccionado.

    Returns:
        True si algún filtro difiere del total.
    """
    return bool(tiendas or categorias) or meses != (0, ULTIMO_MES_HISTORIA)
