"""Reglas de coherencia entre variables del formulario.

El API no valida la coherencia entre columnas; la web app evita aquí
las combinaciones imposibles antes de llamar al API.
"""

REZAGOS: tuple[int, ...] = (1, 2, 3, 12)


def rezagos_sin_historia(mes: int) -> list[str]:
    """Lista los rezagos que no existen para el mes elegido.

    Args:
        mes: date_block_num que se predice.

    Returns:
        Nombres de columna de los rezagos anteriores a enero de 2013,
        que deben enviarse como null.
    """
    return [f"cnt_lag_{k}" for k in REZAGOS if mes - k < 0]


def validar(fila: dict, mes: int) -> list[str]:
    """Revisa que las variables ingresadas a mano sean coherentes.

    Args:
        fila: variables del par (None = No disponible).
        mes: date_block_num que se predice.

    Returns:
        Mensajes en español; la lista vacía significa que todo es
        coherente.
    """
    errores: list[str] = []
    nuevo = fila["is_new_item"] == 1
    edad = fila["item_age"]
    recencia = fila["months_since_last_sale"]
    rezagos = {k: fila[f"cnt_lag_{k}"] for k in REZAGOS}

    for columna in rezagos_sin_historia(mes):
        if fila[columna] is not None:
            errores.append(
                f"{columna}: el mes elegido no tiene historia tan antigua; "
                "debe quedar como No disponible."
            )

    if nuevo:
        if edad != 0:
            errores.append(
                "Un producto nuevo debe tener 0 meses desde su primera venta."
            )
        if recencia is not None:
            errores.append(
                "Un producto nuevo no puede tener una última venta previa "
                "en la tienda; deja ese dato como No disponible."
            )
        if any(valor for valor in rezagos.values()):
            errores.append(
                "Un producto nuevo no puede tener ventas en meses "
                "anteriores."
            )
    elif edad is not None and edad < 1:
        errores.append(
            "Si el producto no es nuevo, ya se vendió antes: los meses "
            "desde su primera venta deben ser al menos 1."
        )

    if edad is not None and edad > mes:
        errores.append(
            "Los meses desde la primera venta no pueden superar los meses "
            "transcurridos desde enero de 2013."
        )
    if recencia is not None:
        if edad is not None and recencia > edad:
            errores.append(
                "La última venta en la tienda no puede ser anterior a la "
                "primera venta del producto (meses desde la última venta "
                "mayor que meses desde la primera)."
            )
        if recencia > mes:
            errores.append(
                "Los meses desde la última venta no pueden superar los "
                "meses transcurridos desde enero de 2013."
            )

    for k, valor in rezagos.items():
        if not valor or valor <= 0:
            continue
        if recencia is None:
            errores.append(
                f"Hay ventas hace {k} mes(es), entonces la última venta no "
                "puede quedar como No disponible."
            )
            break
        if recencia > k:
            errores.append(
                f"Hay ventas hace {k} mes(es), entonces los meses desde la "
                f"última venta deben ser como máximo {k}."
            )
            break
    return errores
