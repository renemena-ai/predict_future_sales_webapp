"""Gráficas del Dashboard con Plotly, ajustadas al tema activo."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core.config import PALETAS
from services.data import etiqueta_mes


def paleta_activa() -> dict:
    """Devuelve la paleta del tema claro u oscuro que está activo.

    Returns:
        Colores para textos, rejilla, series y escala de calor.
    """
    tema = st.context.theme.type or "light"
    return PALETAS.get(tema, PALETAS["light"])


def _estilo(figura: go.Figure, alto: int, paleta: dict) -> go.Figure:
    """Aplica fondo transparente, fuentes y rejilla del tema.

    Args:
        figura: figura de Plotly.
        alto: alto en píxeles.
        paleta: colores del tema activo.

    Returns:
        La misma figura con el estilo aplicado.
    """
    figura.update_layout(
        height=alto,
        margin={"l": 70, "r": 20, "t": 40, "b": 60},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": paleta["texto"], "size": 13},
        hoverlabel={"font_size": 13},
        showlegend=False,
    )
    figura.update_xaxes(
        gridcolor=paleta["rejilla"],
        linecolor=paleta["rejilla"],
        zeroline=False,
        automargin=True,
    )
    figura.update_yaxes(
        gridcolor=paleta["rejilla"],
        linecolor=paleta["rejilla"],
        zeroline=False,
        automargin=True,
    )
    return figura


def _mostrar(figura: go.Figure) -> None:
    """Muestra la figura a todo el ancho sin el tema de Streamlit.

    Args:
        figura: figura de Plotly.
    """
    st.plotly_chart(
        figura,
        theme=None,
        width="stretch",
        config={"displaylogo": False},
    )


def grafica_serie_mensual(serie: pd.DataFrame) -> None:
    """Línea de unidades vendidas por mes.

    Args:
        serie: salida de ``serie_mensual``.
    """
    paleta = paleta_activa()
    figura = go.Figure(
        go.Scatter(
            x=serie["periodo"],
            y=serie["unidades"],
            mode="lines+markers",
            line={"color": paleta["principal"], "width": 2.5},
            marker={"size": 6},
            customdata=serie["ingresos"],
            hovertemplate=(
                "%{x}<br>Unidades: %{y:,.0f}"
                "<br>Ingresos: %{customdata:,.0f} RUB<extra></extra>"
            ),
        )
    )
    figura.update_yaxes(title_text="Unidades vendidas")
    figura.update_xaxes(type="category")
    _mostrar(_estilo(figura, 380, paleta))


def grafica_barras(
    tabla: pd.DataFrame, titulo_eje: str, alto_por_barra: int = 22
) -> None:
    """Barras horizontales ordenadas de mayor a menor.

    Args:
        tabla: datos con ``etiqueta``, ``unidades`` e ``ingresos``.
        titulo_eje: texto del eje de categorías.
        alto_por_barra: píxeles por barra para que todo sea legible.
    """
    paleta = paleta_activa()
    ordenada = tabla.sort_values("unidades")
    # Los nombres largos se recortan en el eje; el texto completo
    # aparece al pasar el cursor.
    corta = ordenada["etiqueta"].where(
        ordenada["etiqueta"].str.len() <= 48,
        ordenada["etiqueta"].str.slice(0, 47) + "…",
    )
    figura = go.Figure(
        go.Bar(
            x=ordenada["unidades"],
            y=corta,
            orientation="h",
            marker_color=paleta["principal"],
            customdata=ordenada[["etiqueta", "ingresos"]].to_numpy(),
            hovertemplate=(
                "%{customdata[0]}<br>Unidades: %{x:,.0f}"
                "<br>Ingresos: %{customdata[1]:,.0f} RUB<extra></extra>"
            ),
        )
    )
    figura.update_xaxes(title_text="Unidades vendidas")
    figura.update_yaxes(title_text=titulo_eje, automargin=True)
    alto = max(260, alto_por_barra * len(ordenada) + 80)
    _mostrar(_estilo(figura, alto, paleta))


def grafica_mapa_calor(matriz: pd.DataFrame, nombres: dict) -> None:
    """Mapa de calor de unidades por tienda y mes.

    Args:
        matriz: salida de ``matriz_tienda_mes``.
        nombres: etiqueta (ID y nombre) de cada tienda.
    """
    paleta = paleta_activa()
    escala = paleta["escala"]
    figura = go.Figure(
        go.Heatmap(
            z=matriz.values,
            x=[etiqueta_mes(int(m)) for m in matriz.columns],
            y=[nombres.get(t, str(t)) for t in matriz.index],
            colorscale=[
                [i / (len(escala) - 1), color]
                for i, color in enumerate(escala)
            ],
            colorbar={"title": {"text": "Unidades"}},
            hovertemplate=(
                "%{y}<br>%{x}<br>Unidades: %{z:,.0f}<extra></extra>"
            ),
        )
    )
    figura.update_yaxes(autorange="reversed", automargin=True)
    figura.update_xaxes(type="category", tickangle=-45)
    alto = max(320, 18 * len(matriz) + 120)
    _mostrar(_estilo(figura, alto, paleta))


def grafica_estacionalidad(tabla: pd.DataFrame) -> None:
    """Dos paneles: unidades e ingresos promedio por mes del año.

    Se usan paneles separados en lugar de un doble eje para que cada
    medida tenga su propia escala sin confundir.

    Args:
        tabla: salida de ``estacionalidad``.
    """
    paleta = paleta_activa()
    figura = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "Unidades promedio por mes",
            "Ingresos promedio por mes (RUB)",
        ),
        horizontal_spacing=0.08,
    )
    figura.add_trace(
        go.Bar(
            x=tabla["mes"],
            y=tabla["unidades"],
            marker_color=paleta["principal"],
            hovertemplate="%{x}<br>Unidades: %{y:,.0f}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    figura.add_trace(
        go.Bar(
            x=tabla["mes"],
            y=tabla["ingresos"],
            marker_color=paleta["secundario"],
            hovertemplate="%{x}<br>Ingresos: %{y:,.0f} RUB<extra></extra>",
        ),
        row=1,
        col=2,
    )
    figura.update_annotations(font={"color": paleta["texto"], "size": 14})
    _mostrar(_estilo(figura, 360, paleta))
