"""Vista del Dashboard: filtros, KPIs, gráficas y tabla.

Funciona sin el API: solo lee los datos de la carpeta data/.
"""

import streamlit as st

from components.filtros import dibujar_filtros, hay_filtros
from components.graficas import (
    grafica_barras,
    grafica_estacionalidad,
    grafica_mapa_calor,
    grafica_serie_mensual,
)
from components.kpis import dibujar_kpis
from components.tabla import dibujar_tabla
from core.config import ULTIMO_MES_HISTORIA
from services.data import (
    calcular_kpis,
    cargar_catalogos,
    estacionalidad,
    filtrar,
    matriz_tienda_mes,
    productos_mas_vendidos,
    serie_mensual,
    tabla_detalle,
    ventas_por,
    ventas_por_tienda_categoria,
)


def mostrar_dashboard() -> None:
    """Dibuja la sección de analítica de ventas históricas."""
    st.title("Dashboard de ventas")
    st.caption(
        "Ventas mensuales de enero de 2013 a octubre de 2015. Los nombres "
        "en ruso se muestran junto con su ID."
    )
    catalogos = cargar_catalogos()
    tiendas, categorias, meses = dibujar_filtros(
        catalogos["tiendas"], catalogos["categorias"]
    )

    base = ventas_por_tienda_categoria()
    datos = filtrar(base, tiendas, categorias, meses)
    if datos.empty:
        st.warning(
            "No hay ventas con los filtros elegidos. Prueba con otra "
            "combinación de tiendas, categorías o meses."
        )
        return

    nombre_tienda = catalogos["tiendas"].set_index("shop_id")[
        "etiqueta"
    ].to_dict()
    dibujar_kpis(
        calcular_kpis(datos, meses),
        calcular_kpis(base, (0, ULTIMO_MES_HISTORIA)),
        nombre_tienda,
        hay_filtros(tiendas, categorias, meses),
    )

    st.subheader("Evolución mensual de las ventas")
    grafica_serie_mensual(serie_mensual(datos))

    st.subheader("Ventas por tienda")
    grafica_barras(
        ventas_por(datos, "shop_id", catalogos["tiendas"]), "Tienda"
    )

    st.subheader("Categorías y productos más vendidos")
    tab_categorias, tab_productos = st.tabs(
        ["Top 15 categorías", "Top 15 productos"]
    )
    with tab_categorias:
        grafica_barras(
            ventas_por(
                datos, "item_category_id", catalogos["categorias"]
            ).head(15),
            "Categoría",
        )
    with tab_productos:
        grafica_barras(
            productos_mas_vendidos(tiendas, categorias, meses),
            "Producto",
        )

    st.subheader("Mapa de calor: tienda por mes")
    grafica_mapa_calor(matriz_tienda_mes(datos), nombre_tienda)

    st.subheader("Estacionalidad")
    grafica_estacionalidad(estacionalidad(datos))

    dibujar_tabla(tabla_detalle(datos))
