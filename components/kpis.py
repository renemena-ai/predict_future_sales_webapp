"""Tarjetas de indicadores (KPIs) del Dashboard."""

import streamlit as st


def _abreviar(valor: float) -> str:
    """Abrevia un número grande: 1.2 M, 35.4 mil.

    Args:
        valor: número a mostrar.

    Returns:
        Texto corto con la magnitud.
    """
    if abs(valor) >= 1e9:
        return f"{valor / 1e9:,.2f} mil M"
    if abs(valor) >= 1e6:
        return f"{valor / 1e6:,.2f} M"
    if abs(valor) >= 1e3:
        return f"{valor / 1e3:,.1f} mil"
    return f"{valor:,.1f}"


def _variacion(filtrado: float, total: float) -> str | None:
    """Calcula la variación porcentual del valor filtrado vs el total.

    Args:
        filtrado: valor con filtros.
        total: valor sin filtros.

    Returns:
        Texto como '-85.3% vs total' o None si no aplica.
    """
    if not total:
        return None
    return f"{(filtrado / total - 1) * 100:+.1f}% vs total"


def dibujar_kpis(
    actual: dict,
    total: dict,
    nombre_tienda: dict[int, str],
    con_filtros: bool,
) -> None:
    """Dibuja los cuatro KPIs en una fila.

    Args:
        actual: indicadores con los filtros aplicados.
        total: indicadores sin filtros.
        nombre_tienda: etiqueta (ID y nombre) de cada tienda.
        con_filtros: si es True, cada KPI muestra su variación
            porcentual contra el total.
    """
    columnas = st.columns(4)
    metricas = [
        (
            "Unidades vendidas",
            _abreviar(actual["unidades"]),
            _variacion(actual["unidades"], total["unidades"]),
            "Suma de unidades netas (ventas menos devoluciones).",
        ),
        (
            "Ingresos (RUB)",
            _abreviar(actual["ingresos"]),
            _variacion(actual["ingresos"], total["ingresos"]),
            "Precio por unidades vendidas, en rublos.",
        ),
        (
            "Ventas mensuales promedio",
            _abreviar(actual["promedio_mensual"]) + " u.",
            _variacion(
                actual["promedio_mensual"], total["promedio_mensual"]
            ),
            "Unidades vendidas por mes en el rango elegido.",
        ),
        (
            "Tienda con más ventas",
            (
                f"Tienda {actual['tienda_top']}"
                if actual["tienda_top"] is not None
                else "Sin datos"
            ),
            _variacion(
                actual["tienda_top_unidades"], total["tienda_top_unidades"]
            ),
            f"{nombre_tienda.get(actual['tienda_top'], '')}: "
            f"{actual['tienda_top_unidades']:,.0f} unidades. La variación "
            "compara sus unidades con las de la tienda líder del total.",
        ),
    ]
    for columna, (titulo, valor, variacion, ayuda) in zip(
        columnas, metricas
    ):
        columna.metric(
            titulo,
            valor,
            delta=variacion if con_filtros else None,
            delta_color="off",
            help=ayuda,
            border=True,
        )
