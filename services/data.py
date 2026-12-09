"""Carga de datos (con caché), filtros, agregaciones y variables del
modelo calculadas desde el histórico.

Esta capa no dibuja nada: solo devuelve DataFrames y diccionarios.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

from core.config import (
    ANIO_INICIAL,
    CARPETA_DATOS,
    DIAS_POR_MES,
    MESES_ES,
)


def etiqueta_mes(mes: int) -> str:
    """Convierte un date_block_num en texto, por ejemplo 'Nov 2015'.

    Args:
        mes: índice de mes (0 = enero de 2013).

    Returns:
        Abreviatura del mes y año.
    """
    return f"{MESES_ES[mes % 12]} {ANIO_INICIAL + mes // 12}"


@st.cache_data(show_spinner="Cargando catálogos...")
def cargar_catalogos() -> dict[str, pd.DataFrame]:
    """Lee los catálogos de tiendas, categorías y productos.

    Returns:
        Diccionario con las llaves tiendas, categorias y productos. Cada
        tabla incluye una columna ``etiqueta`` con el ID y el nombre.
    """
    tiendas = pd.read_csv(CARPETA_DATOS / "tiendas.csv")
    tiendas["etiqueta"] = (
        tiendas["shop_id"].astype(str) + " · " + tiendas["nombre"]
    )
    categorias = pd.read_csv(CARPETA_DATOS / "categorias.csv")
    categorias["etiqueta"] = (
        categorias["item_category_id"].astype(str)
        + " · "
        + categorias["categoria"]
    )
    productos = pd.read_parquet(CARPETA_DATOS / "productos.parquet")
    productos["etiqueta"] = (
        productos["item_id"].astype(str) + " · " + productos["nombre"]
    )
    return {
        "tiendas": tiendas,
        "categorias": categorias,
        "productos": productos,
    }


@st.cache_data(show_spinner="Cargando ventas...")
def cargar_ventas() -> pd.DataFrame:
    """Lee las ventas mensuales por tienda y producto.

    Returns:
        Ventas con unidades e ingresos por mes, tienda y producto.
    """
    return pd.read_parquet(CARPETA_DATOS / "ventas_mensuales.parquet")


@st.cache_data(show_spinner=False)
def ventas_por_tienda_categoria() -> pd.DataFrame:
    """Agrega las ventas por mes, tienda y categoría.

    Returns:
        Tabla ligera que alimenta los KPIs y casi todas las gráficas.
    """
    return (
        cargar_ventas()
        .groupby(
            ["date_block_num", "shop_id", "item_category_id"],
            as_index=False,
        )[["unidades", "ingresos"]]
        .sum()
    )


def filtrar(
    datos: pd.DataFrame,
    tiendas: list[int],
    categorias: list[int],
    meses: tuple[int, int],
) -> pd.DataFrame:
    """Aplica los filtros del Dashboard.

    Args:
        datos: tabla con date_block_num, shop_id e item_category_id.
        tiendas: IDs seleccionados; lista vacía equivale a todas.
        categorias: IDs seleccionados; lista vacía equivale a todas.
        meses: primer y último date_block_num del rango.

    Returns:
        Filas que cumplen los tres filtros.
    """
    mascara = datos["date_block_num"].between(*meses)
    if tiendas:
        mascara &= datos["shop_id"].isin(tiendas)
    if categorias:
        mascara &= datos["item_category_id"].isin(categorias)
    return datos[mascara]


def calcular_kpis(datos: pd.DataFrame, meses: tuple[int, int]) -> dict:
    """Calcula los cuatro indicadores del Dashboard.

    Args:
        datos: ventas por mes, tienda y categoría (ya filtradas).
        meses: rango de meses, para el promedio mensual.

    Returns:
        Unidades, ingresos, unidades promedio por mes y la tienda con
        más unidades (ID y unidades).
    """
    n_meses = meses[1] - meses[0] + 1
    por_tienda = datos.groupby("shop_id")["unidades"].sum()
    return {
        "unidades": float(datos["unidades"].sum()),
        "ingresos": float(datos["ingresos"].sum()),
        "promedio_mensual": float(datos["unidades"].sum() / n_meses),
        "tienda_top": int(por_tienda.idxmax()) if len(por_tienda) else None,
        "tienda_top_unidades": (
            float(por_tienda.max()) if len(por_tienda) else 0.0
        ),
    }


def serie_mensual(datos: pd.DataFrame) -> pd.DataFrame:
    """Suma unidades e ingresos por mes.

    Args:
        datos: ventas filtradas.

    Returns:
        Una fila por mes con su etiqueta de texto.
    """
    serie = (
        datos.groupby("date_block_num", as_index=False)[
            ["unidades", "ingresos"]
        ]
        .sum()
        .sort_values("date_block_num")
    )
    serie["periodo"] = serie["date_block_num"].map(etiqueta_mes)
    return serie


def ventas_por(
    datos: pd.DataFrame, llave: str, catalogo: pd.DataFrame
) -> pd.DataFrame:
    """Suma las ventas por tienda o por categoría y les pone nombre.

    Args:
        datos: ventas filtradas.
        llave: ``shop_id`` o ``item_category_id``.
        catalogo: catálogo con la llave y la columna ``etiqueta``.

    Returns:
        Unidades e ingresos ordenados de mayor a menor.
    """
    tabla = (
        datos.groupby(llave, as_index=False)[["unidades", "ingresos"]]
        .sum()
        .merge(catalogo[[llave, "etiqueta"]], on=llave, how="left")
    )
    return tabla.sort_values("unidades", ascending=False)


def productos_mas_vendidos(
    tiendas: list[int],
    categorias: list[int],
    meses: tuple[int, int],
    cantidad: int = 15,
) -> pd.DataFrame:
    """Lista los productos con más unidades según los filtros.

    Args:
        tiendas: IDs de tienda seleccionados (vacío = todas).
        categorias: IDs de categoría seleccionados (vacío = todas).
        meses: rango de meses.
        cantidad: número de productos a devolver.

    Returns:
        Productos con su etiqueta, unidades e ingresos.
    """
    datos = filtrar(cargar_ventas(), tiendas, categorias, meses)
    top = (
        datos.groupby("item_id", as_index=False)[["unidades", "ingresos"]]
        .sum()
        .nlargest(cantidad, "unidades")
    )
    productos = cargar_catalogos()["productos"]
    return top.merge(productos[["item_id", "etiqueta"]], on="item_id")


def matriz_tienda_mes(datos: pd.DataFrame) -> pd.DataFrame:
    """Arma la matriz de unidades por tienda (filas) y mes (columnas).

    Args:
        datos: ventas filtradas.

    Returns:
        Tabla dinámica con las tiendas ordenadas por ventas totales.
    """
    matriz = datos.pivot_table(
        index="shop_id",
        columns="date_block_num",
        values="unidades",
        aggfunc="sum",
        fill_value=0,
    )
    orden = matriz.sum(axis=1).sort_values(ascending=False).index
    return matriz.loc[orden]


def estacionalidad(datos: pd.DataFrame) -> pd.DataFrame:
    """Promedia las ventas mensuales por mes del año.

    Args:
        datos: ventas filtradas.

    Returns:
        Una fila por mes del año (1 a 12) con el promedio de unidades
        e ingresos de los años disponibles.
    """
    serie = serie_mensual(datos)
    serie["mes_del_anio"] = serie["date_block_num"] % 12 + 1
    promedio = serie.groupby("mes_del_anio", as_index=False)[
        ["unidades", "ingresos"]
    ].mean()
    promedio["mes"] = promedio["mes_del_anio"].map(
        lambda m: MESES_ES[m - 1]
    )
    return promedio


def tabla_detalle(datos: pd.DataFrame) -> pd.DataFrame:
    """Prepara la tabla desplegable con nombres en español.

    Args:
        datos: ventas por mes, tienda y categoría filtradas.

    Returns:
        Tabla con mes, tienda, ciudad, categoría, familia, unidades e
        ingresos.
    """
    catalogos = cargar_catalogos()
    tabla = datos.merge(
        catalogos["tiendas"][["shop_id", "nombre", "ciudad_es"]],
        on="shop_id",
        how="left",
    ).merge(
        catalogos["categorias"][
            ["item_category_id", "categoria", "familia"]
        ],
        on="item_category_id",
        how="left",
    )
    tabla["periodo"] = tabla["date_block_num"].map(etiqueta_mes)
    tabla["tienda"] = tabla["shop_id"].astype(str) + " · " + tabla["nombre"]
    columnas = [
        "date_block_num",
        "periodo",
        "tienda",
        "ciudad_es",
        "categoria",
        "familia",
        "unidades",
        "ingresos",
    ]
    return tabla.sort_values(["date_block_num", "shop_id"])[columnas]


@dataclass
class Historial:
    """Tablas precalculadas para obtener las variables del modelo.

    Reproduce la construcción de variables del proyecto de
    investigación (``features.py``): la malla mensual usa las tiendas
    de test activas en el mes y los productos vendidos en el mes.
    """

    venta_par: pd.Series
    tiendas_activas: pd.Series
    vendidos: set
    n_productos: pd.Series
    n_productos_cat: pd.Series
    total_producto: pd.Series
    total_tienda: pd.Series
    total_categoria: pd.Series
    total_tienda_cat: pd.Series
    precios: pd.Series
    primera_venta: pd.Series
    meses_con_venta: pd.Series
    categoria_de: pd.Series
    tipo_de: pd.Series
    ciudad_de: pd.Series


@st.cache_resource(show_spinner="Preparando el histórico de ventas...")
def cargar_historial() -> Historial:
    """Construye las tablas que usa :func:`calcular_variables`.

    Returns:
        Objeto Historial que se reutiliza en todas las sesiones.
    """
    ventas = cargar_ventas()
    catalogos = cargar_catalogos()
    tiendas = catalogos["tiendas"]
    tiendas_test = set(tiendas.loc[tiendas["en_test"], "shop_id"])
    malla = ventas[ventas["shop_id"].isin(tiendas_test)]
    vendidos = ventas[
        ["date_block_num", "item_id", "item_category_id"]
    ].drop_duplicates()
    con_venta = ventas[ventas["hubo_venta"]]
    precios = pd.read_parquet(CARPETA_DATOS / "precios_mensuales.parquet")
    return Historial(
        venta_par=malla.set_index(
            ["date_block_num", "shop_id", "item_id"]
        )["unidades"],
        tiendas_activas=malla.groupby("date_block_num")["shop_id"].nunique(),
        vendidos=set(zip(vendidos["date_block_num"], vendidos["item_id"])),
        n_productos=vendidos.groupby("date_block_num").size(),
        n_productos_cat=vendidos.groupby(
            ["date_block_num", "item_category_id"]
        ).size(),
        total_producto=malla.groupby(["date_block_num", "item_id"])[
            "unidades"
        ].sum(),
        total_tienda=malla.groupby(["date_block_num", "shop_id"])[
            "unidades"
        ].sum(),
        total_categoria=malla.groupby(
            ["date_block_num", "item_category_id"]
        )["unidades"].sum(),
        total_tienda_cat=malla.groupby(
            ["date_block_num", "shop_id", "item_category_id"]
        )["unidades"].sum(),
        precios=precios.set_index(["item_id", "date_block_num"])[
            "precio_promedio"
        ].sort_index(),
        primera_venta=con_venta.groupby("item_id")["date_block_num"].min(),
        meses_con_venta=con_venta.set_index(["shop_id", "item_id"])[
            "date_block_num"
        ].sort_index(),
        categoria_de=catalogos["productos"].set_index("item_id")[
            "item_category_id"
        ],
        tipo_de=catalogos["categorias"].set_index("item_category_id")[
            "item_type"
        ],
        ciudad_de=tiendas.set_index("shop_id")["ciudad"],
    )


def _ultimo_anterior(serie: pd.Series, llave: tuple, mes: int) -> int | None:
    """Devuelve el último mes menor a ``mes`` registrado para una llave.

    Args:
        serie: serie con índice ordenado cuyo valor o nivel final es el
            mes.
        llave: llave de los primeros niveles del índice.
        mes: mes de referencia (excluido).

    Returns:
        El mes encontrado o None si no hay ninguno.
    """
    try:
        valores = serie.loc[llave]
    except KeyError:
        return None
    meses = np.atleast_1d(
        valores.index if serie.name == "precio_promedio" else valores
    ).astype(int)
    previos = meses[meses < mes]
    return int(previos.max()) if previos.size else None


def calcular_variables(
    historial: Historial, tienda: int, producto: int, mes: int
) -> dict:
    """Calcula las 18 variables del modelo para un par y un mes.

    Solo usa meses anteriores a ``mes``, igual que el entrenamiento.

    Args:
        historial: tablas precalculadas.
        tienda: ID de la tienda (una de las 42 de test).
        producto: ID del producto.
        mes: date_block_num que se predice (1 a 34).

    Returns:
        Diccionario con las columnas que espera el API. Los valores
        sin historia son None.
    """
    categoria = int(historial.categoria_de[producto])
    variables: dict = {}
    for rezago in (1, 2, 3, 12):
        previo = mes - rezago
        variables[f"cnt_lag_{rezago}"] = (
            None
            if previo < 0
            else float(
                historial.venta_par.get((previo, tienda, producto), 0.0)
            )
        )

    previo = mes - 1
    promedios = (
        "item_mean_lag_1",
        "shop_mean_lag_1",
        "cat_mean_lag_1",
        "shop_cat_mean_lag_1",
    )
    if previo < 0:
        variables.update({nombre: None for nombre in promedios})
    else:
        activas = int(historial.tiendas_activas.get(previo, 0))
        tienda_activa = (previo, tienda) in historial.total_tienda.index
        n_cat = int(historial.n_productos_cat.get((previo, categoria), 0))
        vendido = (previo, producto) in historial.vendidos
        variables["item_mean_lag_1"] = (
            float(historial.total_producto.get((previo, producto), 0.0))
            / activas
            if vendido and activas
            else 0.0
        )
        variables["shop_mean_lag_1"] = (
            float(historial.total_tienda.get((previo, tienda), 0.0))
            / int(historial.n_productos.get(previo, 1))
            if tienda_activa
            else 0.0
        )
        variables["cat_mean_lag_1"] = (
            float(historial.total_categoria.get((previo, categoria), 0.0))
            / (activas * n_cat)
            if n_cat and activas
            else 0.0
        )
        variables["shop_cat_mean_lag_1"] = (
            float(
                historial.total_tienda_cat.get(
                    (previo, tienda, categoria), 0.0
                )
            )
            / n_cat
            if n_cat and tienda_activa
            else 0.0
        )

    mes_precio = _ultimo_anterior(historial.precios, (producto,), mes)
    variables["item_price_last"] = (
        None
        if mes_precio is None
        else float(historial.precios.loc[(producto, mes_precio)])
    )

    primera = historial.primera_venta.get(producto)
    nuevo = primera is None or primera >= mes
    variables["is_new_item"] = int(nuevo)
    variables["item_age"] = 0.0 if nuevo else float(mes - primera)

    ultima = _ultimo_anterior(
        historial.meses_con_venta, (tienda, producto), mes
    )
    variables["months_since_last_sale"] = (
        None if ultima is None else float(mes - ultima)
    )

    variables.update(variables_derivadas(historial, tienda, producto, mes))
    return variables


def variables_derivadas(
    historial: Historial, tienda: int, producto: int, mes: int
) -> dict:
    """Obtiene las variables que dependen solo de la selección.

    Args:
        historial: tablas precalculadas.
        tienda: ID de la tienda.
        producto: ID del producto.
        mes: date_block_num que se predice.

    Returns:
        Tienda, categoría, tipo de producto, ciudad, mes del año y días
        del mes.
    """
    categoria = int(historial.categoria_de[producto])
    ciudad = historial.ciudad_de.get(tienda)
    mes_del_anio = mes % 12 + 1
    return {
        "shop_id": int(tienda),
        "item_category_id": categoria,
        "item_type": str(historial.tipo_de[categoria]),
        "city": None if pd.isna(ciudad) else str(ciudad),
        "month": mes_del_anio,
        "days_in_month": DIAS_POR_MES[mes_del_anio - 1],
    }


@st.cache_data(show_spinner=False)
def opciones_prediccion() -> dict[str, dict[int, str]]:
    """Lista las tiendas y productos que se pueden predecir.

    Se usan las 42 tiendas y los 5,100 productos del archivo de test
    de Kaggle, que son los que el modelo debe estimar.

    Returns:
        Diccionarios ``tiendas`` y ``productos`` de ID a etiqueta.
    """
    catalogos = cargar_catalogos()
    pares = pd.read_parquet(CARPETA_DATOS / "pares_test.parquet")
    tiendas = catalogos["tiendas"]
    tiendas = tiendas[tiendas["shop_id"].isin(pares["shop_id"])]
    productos = catalogos["productos"]
    productos = productos[productos["item_id"].isin(pares["item_id"])]
    return {
        "tiendas": tiendas.set_index("shop_id")["etiqueta"].to_dict(),
        "productos": productos.set_index("item_id")["etiqueta"].to_dict(),
    }


def nombres_derivados(variables: dict) -> dict[str, str]:
    """Traduce las variables derivadas a textos para mostrar.

    Args:
        variables: salida de ``variables_derivadas``.

    Returns:
        Textos en español de categoría, tipo, ciudad, mes y días.
    """
    catalogos = cargar_catalogos()
    categorias = catalogos["categorias"].set_index("item_category_id")
    tiendas = catalogos["tiendas"].set_index("shop_id")
    categoria = variables["item_category_id"]
    ciudad = variables["city"]
    ciudad_es = tiendas.loc[variables["shop_id"], "ciudad_es"]
    return {
        "item_category_id": categorias.loc[categoria, "etiqueta"],
        "item_type": variables["item_type"],
        "city": (
            "No disponible"
            if ciudad is None
            else f"{ciudad} ({ciudad_es})"
        ),
        "month": MESES_ES[variables["month"] - 1],
        "days_in_month": str(variables["days_in_month"]),
    }
