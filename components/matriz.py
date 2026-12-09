"""Matriz de varias combinaciones: filas = variables, columnas = pares.

Las variables continuas usan campo numérico porque un slider no cabe en
una columna angosta. Un campo numérico vacío equivale a No disponible.
"""

import streamlit as st

from core.config import (
    ETIQUETA_NO_DISPONIBLE,
    MAX_PARES,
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

PREFIJO: str = "varias"
OPCIONES_MES: list[int] = list(range(1, MES_A_PREDECIR + 1))
SI_NO: dict[int, str] = {0: "No", 1: "Sí"}
ANCHO_ETIQUETA: float = 1.6


def _clave(par: int, variable: str) -> str:
    """Arma la llave de session_state de una celda de la matriz.

    Args:
        par: índice del par (desde 0).
        variable: nombre de la columna.

    Returns:
        Llave única, por ejemplo ``varias_2_cnt_lag_1``.
    """
    return f"{PREFIJO}_{par}_{variable}"


def _iniciar_par(par: int) -> None:
    """Carga los valores típicos de un par nuevo.

    Args:
        par: índice del par.
    """
    estado = st.session_state
    estado[_clave(par, "tienda")] = TIENDA_TIPICA
    estado[_clave(par, "producto")] = PRODUCTO_TIPICO
    estado[_clave(par, "mes")] = MES_A_PREDECIR
    for variable, meta in VARIABLES.items():
        estado[_clave(par, variable)] = meta["mediana"]


def _agregar_par() -> None:
    """Agrega un par típico al final (máximo 8)."""
    total = st.session_state[f"{PREFIJO}_n"]
    if total < MAX_PARES:
        _iniciar_par(total)
        st.session_state[f"{PREFIJO}_n"] = total + 1


def _quitar_par() -> None:
    """Quita el último par (mínimo 1)."""
    total = st.session_state[f"{PREFIJO}_n"]
    if total > 1:
        for clave in [
            c
            for c in st.session_state
            if str(c).startswith(f"{PREFIJO}_{total - 1}_")
        ]:
            del st.session_state[clave]
        st.session_state[f"{PREFIJO}_n"] = total - 1


def numero_pares() -> int:
    """Devuelve cuántos pares hay en la matriz, iniciándola si hace falta.

    Returns:
        Número de pares (1 a 8).
    """
    if f"{PREFIJO}_n" not in st.session_state:
        st.session_state[f"{PREFIJO}_n"] = 1
        _iniciar_par(0)
    return st.session_state[f"{PREFIJO}_n"]


def dibujar_botones_pares() -> None:
    """Dibuja los botones + y - para agregar o quitar pares."""
    total = numero_pares()
    mas, menos, texto = st.columns([1, 1, 6])
    mas.button(
        "+ Agregar par",
        on_click=_agregar_par,
        disabled=total >= MAX_PARES,
        width="stretch",
        help="Agrega un par típico al final.",
    )
    menos.button(
        "- Quitar par",
        on_click=_quitar_par,
        disabled=total <= 1,
        width="stretch",
        help="Quita el último par.",
    )
    texto.caption(f"{total} de {MAX_PARES} pares.")


def _fila(etiqueta: str, total: int) -> list:
    """Crea una fila de la matriz: etiqueta y una celda por par.

    Args:
        etiqueta: nombre de la variable.
        total: número de pares.

    Returns:
        Celdas de los pares (sin la de la etiqueta).
    """
    celdas = st.columns(
        [ANCHO_ETIQUETA] + [1] * total, vertical_alignment="center"
    )
    celdas[0].markdown(f"**{etiqueta}**")
    return celdas[1:]


def _celda_manual(par: int, variable: str, mes: int) -> float | int | None:
    """Dibuja el campo editable de una celda.

    Args:
        par: índice del par.
        variable: nombre de la columna.
        mes: date_block_num que se predice en ese par.

    Returns:
        Valor ingresado o None si la celda queda vacía.
    """
    meta = VARIABLES[variable]
    clave = _clave(par, variable)
    estado = st.session_state
    # Streamlit borra el estado de los controles que no se dibujaron
    # (por ejemplo, en modo automático); se recupera el valor típico.
    estado.setdefault(clave, meta["mediana"])
    if meta["tipo"] == "binaria":
        return st.selectbox(
            meta["etiqueta"],
            options=list(SI_NO),
            format_func=SI_NO.get,
            key=clave,
            label_visibility="collapsed",
        )
    bloqueada = variable in rezagos_sin_historia(mes)
    minimo, maximo = meta["rango"]
    if variable in ("item_age", "months_since_last_sale"):
        maximo = min(maximo, mes)
    actual = estado.get(clave)
    if bloqueada:
        estado[clave] = None
    elif actual is not None:
        estado[clave] = type(actual)(min(max(actual, minimo), maximo))
    entero = meta["tipo"] == "conteo"
    return st.number_input(
        meta["etiqueta"],
        min_value=int(minimo) if entero else float(minimo),
        max_value=int(maximo) if entero else float(maximo),
        step=int(meta["paso"]) if entero else float(meta["paso"]),
        key=clave,
        disabled=bloqueada,
        placeholder=ETIQUETA_NO_DISPONIBLE,
        label_visibility="collapsed",
        help=(
            "Este mes no tiene historia tan antigua."
            if bloqueada
            else "Deja la celda vacía para enviar No disponible (null)."
            if meta["puede_faltar"]
            else None
        ),
    )


def _texto_calculado(variable: str, valor: float | int | None) -> str:
    """Formatea un valor calculado desde el histórico.

    Args:
        variable: nombre de la columna.
        valor: valor calculado.

    Returns:
        Texto para la celda.
    """
    if valor is None:
        return ETIQUETA_NO_DISPONIBLE
    if VARIABLES[variable]["tipo"] == "binaria":
        return SI_NO[int(valor)]
    if VARIABLES[variable]["tipo"] == "conteo":
        return f"{valor:,.0f}"
    return f"{valor:,.2f}"


def dibujar_matriz(opciones: dict) -> tuple[list[dict], list[str], dict]:
    """Dibuja la matriz completa de pares.

    Args:
        opciones: tiendas y productos disponibles (ID a etiqueta).

    Returns:
        Filas para el API (una por par), errores de coherencia con el
        número de par y la descripción de cada par para el modal.
    """
    total = numero_pares()
    historial = cargar_historial()
    automatico = st.toggle(
        "Calcular el historial desde las ventas registradas",
        value=True,
        key=f"{PREFIJO}_auto",
        help=(
            "Activado: el historial de cada par se calcula del histórico. "
            "Desactivado: se ingresa a mano desde valores típicos."
        ),
    )
    encabezado = _fila("Variable", total)
    for par, celda in enumerate(encabezado):
        celda.markdown(f"**Par {par + 1}**")

    tiendas, productos, meses = [], [], []
    with st.expander(SECCIONES["tienda_producto"], expanded=True):
        for par, celda in enumerate(_fila("Tienda", total)):
            with celda:
                tiendas.append(
                    st.selectbox(
                        "Tienda",
                        options=list(opciones["tiendas"]),
                        format_func=opciones["tiendas"].get,
                        key=_clave(par, "tienda"),
                        label_visibility="collapsed",
                    )
                )
        for par, celda in enumerate(_fila("Producto", total)):
            with celda:
                productos.append(
                    st.selectbox(
                        "Producto",
                        options=list(opciones["productos"]),
                        format_func=opciones["productos"].get,
                        key=_clave(par, "producto"),
                        label_visibility="collapsed",
                    )
                )

    with st.expander(SECCIONES["mes"], expanded=True):
        for par, celda in enumerate(_fila("Mes a predecir", total)):
            with celda:
                meses.append(
                    st.selectbox(
                        "Mes a predecir",
                        options=OPCIONES_MES,
                        format_func=etiqueta_mes,
                        key=_clave(par, "mes"),
                        label_visibility="collapsed",
                    )
                )

    filas = [
        variables_derivadas(historial, tiendas[p], productos[p], meses[p])
        for p in range(total)
    ]
    textos = [nombres_derivados(fila) for fila in filas]
    with st.expander("Datos derivados de la selección"):
        for variable, etiqueta in VARIABLES_DERIVADAS.items():
            for par, celda in enumerate(_fila(etiqueta, total)):
                celda.text(textos[par][variable])

    calculadas = [
        calcular_variables(historial, tiendas[p], productos[p], meses[p])
        for p in range(total)
    ]
    for seccion in ("historial", "mes_anterior", "precio"):
        with st.expander(SECCIONES[seccion], expanded=True):
            for variable, meta in VARIABLES.items():
                if meta["seccion"] != seccion:
                    continue
                for par, celda in enumerate(_fila(meta["etiqueta"], total)):
                    with celda:
                        if automatico:
                            valor = calculadas[par][variable]
                            st.text(_texto_calculado(variable, valor))
                        else:
                            valor = _celda_manual(par, variable, meses[par])
                    filas[par][variable] = valor

    errores = []
    if not automatico:
        for par, fila in enumerate(filas):
            errores += [
                f"Par {par + 1}: {mensaje}"
                for mensaje in validar(fila, meses[par])
            ]
    descripcion = {
        par: {
            "tienda": opciones["tiendas"][tiendas[par]],
            "producto": opciones["productos"][productos[par]],
            "mes": etiqueta_mes(meses[par]),
        }
        for par in range(total)
    }
    return filas, errores, descripcion
