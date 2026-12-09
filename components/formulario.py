"""Formulario de una combinación tienda-producto.

Cada variable del modelo usa el control que pide su tipo: slider para
continuas, campo numérico para conteos y lista con búsqueda para
categóricas e identificadores.
"""

import streamlit as st

from core.config import (
    ETIQUETA_NO_DISPONIBLE,
    MES_A_PREDECIR,
    PRODUCTO_TIPICO,
    SECCIONES,
    TIENDA_TIPICA,
    VARIABLES,
    VARIABLES_DERIVADAS,
)
from services.data import (
    calcular_variables,
    cargar_historial,
    etiqueta_mes,
    nombres_derivados,
    variables_derivadas,
)
from services.validacion import rezagos_sin_historia, validar

PREFIJO: str = "una"
OPCIONES_MES: list[int] = list(range(1, MES_A_PREDECIR + 1))
SI_NO: dict[int, str] = {0: "No", 1: "Sí"}


def _clave(variable: str, sufijo: str = "") -> str:
    """Arma la llave de session_state de un control del formulario.

    Args:
        variable: nombre de la columna.
        sufijo: texto opcional, por ejemplo ``na``.

    Returns:
        Llave única, por ejemplo ``una_cnt_lag_1_na``.
    """
    return f"{PREFIJO}_{variable}" + (f"_{sufijo}" if sufijo else "")


def _maximo(variable: str, mes: int) -> float:
    """Devuelve el máximo permitido de una variable para el mes elegido.

    Args:
        variable: nombre de la columna.
        mes: date_block_num que se predice.

    Returns:
        Límite superior del control.
    """
    tope = VARIABLES[variable]["rango"][1]
    if variable in ("item_age", "months_since_last_sale"):
        return min(tope, mes)
    return tope


def _inicializar() -> None:
    """Carga los valores típicos la primera vez que se abre la vista."""
    estado = st.session_state
    estado.setdefault(_clave("tienda"), TIENDA_TIPICA)
    estado.setdefault(_clave("producto"), PRODUCTO_TIPICO)
    estado.setdefault(_clave("mes"), MES_A_PREDECIR)
    estado.setdefault(_clave("auto"), True)
    for variable, meta in VARIABLES.items():
        estado.setdefault(_clave(variable), meta["mediana"])
        if meta["puede_faltar"]:
            estado.setdefault(_clave(variable, "na"), False)


def _control_manual(variable: str, mes: int) -> float | int | None:
    """Dibuja el control editable de una variable.

    Args:
        variable: nombre de la columna.
        mes: date_block_num que se predice.

    Returns:
        Valor elegido o None si se marcó No disponible.
    """
    meta = VARIABLES[variable]
    estado = st.session_state
    bloqueada = variable in rezagos_sin_historia(mes)
    if meta["puede_faltar"] and bloqueada:
        estado[_clave(variable, "na")] = True
    falta = False
    if meta["puede_faltar"]:
        falta = st.checkbox(
            ETIQUETA_NO_DISPONIBLE,
            key=_clave(variable, "na"),
            disabled=bloqueada,
            help=(
                "Este mes no tiene historia tan antigua."
                if bloqueada
                else "Se envía como null y el pipeline lo imputa."
            ),
        )

    if meta["tipo"] == "binaria":
        return st.selectbox(
            meta["etiqueta"],
            options=list(SI_NO),
            format_func=SI_NO.get,
            key=_clave(variable),
        )

    minimo = meta["rango"][0]
    maximo = _maximo(variable, mes)
    actual = estado[_clave(variable)]
    estado[_clave(variable)] = type(actual)(min(max(actual, minimo), maximo))
    if meta["tipo"] == "continua":
        valor = st.slider(
            meta["etiqueta"],
            min_value=float(minimo),
            max_value=float(maximo),
            step=float(meta["paso"]),
            key=_clave(variable),
            disabled=falta,
        )
    else:
        valor = st.number_input(
            meta["etiqueta"],
            min_value=int(minimo),
            max_value=int(maximo),
            step=int(meta["paso"]),
            key=_clave(variable),
            disabled=falta,
        )
    return None if falta else valor


def _control_calculado(variable: str, valor: float | int | None) -> None:
    """Muestra, bloqueado, el valor calculado desde el histórico.

    Args:
        variable: nombre de la columna.
        valor: valor calculado (None = sin historia).
    """
    meta = VARIABLES[variable]
    if meta["tipo"] == "binaria":
        st.selectbox(
            meta["etiqueta"],
            options=[SI_NO[int(valor)]],
            disabled=True,
            key=f"calc_{variable}_{valor}",
        )
        return
    if meta["puede_faltar"]:
        st.checkbox(
            ETIQUETA_NO_DISPONIBLE,
            value=valor is None,
            disabled=True,
            key=f"calc_{variable}_na_{valor}",
        )
    minimo, maximo = meta["rango"]
    mostrado = minimo if valor is None else min(max(valor, minimo), maximo)
    if meta["tipo"] == "continua":
        st.slider(
            meta["etiqueta"],
            min_value=float(minimo),
            max_value=float(maximo),
            value=float(mostrado),
            disabled=True,
            key=f"calc_{variable}_{valor}",
        )
    else:
        st.number_input(
            meta["etiqueta"],
            min_value=int(minimo),
            max_value=int(maximo),
            value=int(mostrado),
            disabled=True,
            key=f"calc_{variable}_{valor}",
        )
    if valor is not None and valor != mostrado:
        st.caption(f"Valor calculado: {valor:,.2f} (fuera del rango típico).")


def _derivadas(textos: dict[str, str], columnas: list[str]) -> None:
    """Muestra variables derivadas como listas bloqueadas.

    Args:
        textos: salida de ``nombres_derivados``.
        columnas: variables derivadas a mostrar.
    """
    for columna in columnas:
        st.selectbox(
            VARIABLES_DERIVADAS[columna],
            options=[textos[columna]],
            disabled=True,
            help="Se calcula a partir de la selección.",
        )


def dibujar_formulario(opciones: dict) -> tuple[dict, list[str]]:
    """Dibuja el formulario completo de una combinación.

    Args:
        opciones: tiendas y productos disponibles (ID a etiqueta).

    Returns:
        Fila con las 18 columnas del modelo y la lista de errores de
        coherencia (vacía si se puede predecir).
    """
    _inicializar()
    historial = cargar_historial()

    with st.expander(SECCIONES["tienda_producto"], expanded=True):
        izquierda, derecha = st.columns(2)
        tienda = izquierda.selectbox(
            "Tienda",
            options=list(opciones["tiendas"]),
            format_func=opciones["tiendas"].get,
            key=_clave("tienda"),
        )
        producto = derecha.selectbox(
            "Producto",
            options=list(opciones["productos"]),
            format_func=opciones["productos"].get,
            key=_clave("producto"),
        )
        derivadas = variables_derivadas(
            historial, tienda, producto, st.session_state[_clave("mes")]
        )
        textos = nombres_derivados(derivadas)
        for columna, variable in zip(
            st.columns(3), ("item_category_id", "item_type", "city")
        ):
            with columna:
                _derivadas(textos, [variable])

    with st.expander(SECCIONES["mes"], expanded=True):
        izquierda, centro, derecha = st.columns(3)
        mes = izquierda.selectbox(
            "Mes a predecir",
            options=OPCIONES_MES,
            format_func=etiqueta_mes,
            key=_clave("mes"),
            help="Noviembre de 2015 es el mes que pide la competencia.",
        )
        derivadas = variables_derivadas(historial, tienda, producto, mes)
        textos = nombres_derivados(derivadas)
        with centro:
            _derivadas(textos, ["month"])
        with derecha:
            _derivadas(textos, ["days_in_month"])

    automatico = st.toggle(
        "Calcular el historial desde las ventas registradas",
        key=_clave("auto"),
        help=(
            "Activado: los rezagos, promedios, precio y ciclo de vida se "
            "calculan del histórico para la tienda, el producto y el mes. "
            "Desactivado: se ingresan a mano desde valores típicos."
        ),
    )
    calculadas = calcular_variables(historial, tienda, producto, mes)

    fila = dict(derivadas)
    for seccion in ("historial", "mes_anterior", "precio"):
        variables = [
            nombre
            for nombre, meta in VARIABLES.items()
            if meta["seccion"] == seccion
        ]
        with st.expander(SECCIONES[seccion], expanded=True):
            columnas = st.columns(2)
            for indice, variable in enumerate(variables):
                with columnas[indice % 2], st.container(border=True):
                    if automatico:
                        _control_calculado(variable, calculadas[variable])
                        fila[variable] = calculadas[variable]
                    else:
                        fila[variable] = _control_manual(variable, mes)

    errores = [] if automatico else validar(fila, mes)
    return fila, errores
