"""Cliente HTTP del API de predicción y manejo de errores.

La web app no carga el modelo: solo lo usa a través del API.
"""

from datetime import datetime
from typing import Any

import numpy as np
import requests

from core.config import API_URL, TIEMPO_ESPERA_SEGUNDOS

FORMATO_API: str = "%Y-%m-%d %H:%M:%S"
FORMATO_PANTALLA: str = "%d/%m/%Y - %H:%M:%S"


class ErrorAPI(Exception):
    """Error al llamar al API, con un mensaje listo para mostrar.

    Args:
        tipo: ``conexion``, ``tiempo``, ``validacion`` o ``servidor``.
        mensaje: explicación en español para el usuario.
    """

    def __init__(self, tipo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.tipo = tipo
        self.mensaje = mensaje


def a_json(valor: Any) -> Any:
    """Convierte tipos de numpy y pandas a tipos nativos de Python.

    Args:
        valor: número, texto, None o valor de numpy.

    Returns:
        Valor serializable como JSON (los NaN pasan a None).
    """
    if valor is None:
        return None
    if isinstance(valor, np.integer):
        return int(valor)
    if isinstance(valor, (float, np.floating)):
        return None if np.isnan(valor) else float(valor)
    return valor


def formatear_fecha(marca: str) -> str:
    """Convierte la fecha del API a dd/mm/aaaa - HH:mm:ss.

    Args:
        marca: fecha y hora en formato YYYY-MM-DD HH:MM:SS.

    Returns:
        Fecha y hora en formato de pantalla.
    """
    return datetime.strptime(marca, FORMATO_API).strftime(FORMATO_PANTALLA)


def _detalle_422(respuesta: requests.Response) -> str:
    """Resume el campo ``detail`` de una respuesta 422 del API.

    Args:
        respuesta: respuesta HTTP con código 422.

    Returns:
        Texto con las columnas y motivos del rechazo.
    """
    try:
        detalle = respuesta.json().get("detail", [])
    except ValueError:
        return respuesta.text
    if isinstance(detalle, list):
        return "; ".join(
            f"{d.get('columna', '')}: {d.get('mensaje', d)}"
            for d in detalle
            if isinstance(d, dict)
        )
    return str(detalle)


def _llamar(metodo: str, ruta: str, cuerpo: Any = None) -> Any:
    """Hace la solicitud HTTP y traduce los errores a ErrorAPI.

    Args:
        metodo: ``GET`` o ``POST``.
        ruta: ruta del endpoint, por ejemplo ``/predict_one_row``.
        cuerpo: contenido JSON para POST.

    Returns:
        Contenido JSON de la respuesta.

    Raises:
        ErrorAPI: si el API no responde, tarda demasiado o rechaza la
            solicitud.
    """
    try:
        respuesta = requests.request(
            metodo,
            f"{API_URL}{ruta}",
            json=cuerpo,
            timeout=TIEMPO_ESPERA_SEGUNDOS,
        )
    # Timeout va primero: ConnectTimeout hereda de ambos errores.
    except requests.exceptions.Timeout as error:
        raise ErrorAPI(
            "tiempo",
            f"El API tardó más de {TIEMPO_ESPERA_SEGUNDOS:.0f} segundos en "
            "responder. Intenta de nuevo en un momento.",
        ) from error
    except requests.exceptions.ConnectionError as error:
        raise ErrorAPI(
            "conexion",
            f"No se pudo conectar con el API en {API_URL}. Verifica que "
            "esté corriendo (uvicorn app.main:app --reload).",
        ) from error

    if respuesta.status_code == 422:
        raise ErrorAPI(
            "validacion",
            "El API rechazó los datos (422): " + _detalle_422(respuesta),
        )
    if respuesta.status_code >= 400:
        raise ErrorAPI(
            "servidor",
            f"El API respondió con error {respuesta.status_code}: "
            f"{respuesta.text[:300]}",
        )
    return respuesta.json()


def estado_api() -> dict:
    """Consulta /health.

    Returns:
        Estado del API y del modelo.

    Raises:
        ErrorAPI: si el API no responde.
    """
    return _llamar("GET", "/health")


def predecir_una(fila: dict) -> dict:
    """Llama a /predict_one_row.

    Args:
        fila: variables del par (pueden incluir columnas adicionales).

    Returns:
        Respuesta con uuid, item_cnt_month y timestamp.

    Raises:
        ErrorAPI: si la solicitud falla.
    """
    cuerpo = {llave: a_json(valor) for llave, valor in fila.items()}
    return _llamar("POST", "/predict_one_row", cuerpo)


def predecir_varias(filas: list[dict]) -> list[dict]:
    """Llama a /predict_multiple_rows.

    Args:
        filas: variables de cada par, en orden.

    Returns:
        Un resultado por par, en el mismo orden.

    Raises:
        ErrorAPI: si la solicitud falla.
    """
    cuerpo = [
        {llave: a_json(valor) for llave, valor in fila.items()}
        for fila in filas
    ]
    return _llamar("POST", "/predict_multiple_rows", cuerpo)
