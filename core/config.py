"""Configuración de la web app: rutas, API, menú y nombres en español."""

import os
from pathlib import Path

RAIZ: Path = Path(__file__).resolve().parents[1]
CARPETA_DATOS: Path = RAIZ / "data"

# URL del API de predicción; se puede cambiar con SALES_API_URL.
API_URL: str = os.environ.get("SALES_API_URL", "http://127.0.0.1:8000")
TIEMPO_ESPERA_SEGUNDOS: float = 20.0

TITULO_APP: str = "Predict Future Sales"
SUBTITULO_APP: str = "Ventas de 1C Company · Rusia, 2013-2015"

MENU: list[dict[str, str]] = [
    {
        "clave": "dashboard",
        "icono": ":material/monitoring:",
        "nombre": "Dashboard",
        "descripcion": "Analítica de las ventas históricas.",
    },
    {
        "clave": "prediccion",
        "icono": ":material/online_prediction:",
        "nombre": "Predicción",
        "descripcion": "Estimación con el API, una o varias "
        "combinaciones tienda-producto.",
    },
]

# date_block_num 0 corresponde a enero de 2013.
ANIO_INICIAL: int = 2013
ULTIMO_MES_HISTORIA: int = 33
MES_A_PREDECIR: int = 34
MESES_ES: list[str] = [
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]
DIAS_POR_MES: list[int] = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# Nombres en español para negocio.
COLUMNAS_ES: dict[str, str] = {
    "date_block_num": "Mes (índice)",
    "periodo": "Mes",
    "shop_id": "ID tienda",
    "tienda": "Tienda",
    "ciudad_es": "Ciudad",
    "item_category_id": "ID categoría",
    "categoria": "Categoría",
    "familia": "Familia",
    "item_id": "ID producto",
    "producto": "Producto",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (RUB)",
}

# Combinación típica: tienda y producto más frecuentes del histórico.
TIENDA_TIPICA: int = 31
PRODUCTO_TIPICO: int = 20949
MAX_PARES: int = 8

# Paletas sobrias para cada tema. La primera es la principal.
PALETAS: dict[str, dict[str, object]] = {
    "light": {
        "principal": "#1f5f8b",
        "secundario": "#c8742c",
        "texto": "#1f2933",
        "texto_suave": "#5c6b7a",
        "rejilla": "#e3e8ee",
        "escala": ["#f2f6fa", "#b9d0e3", "#6f9fc4", "#2f6d9c", "#123f63"],
    },
    "dark": {
        "principal": "#6fb1de",
        "secundario": "#e6a15c",
        "texto": "#e6edf3",
        "texto_suave": "#9aa7b4",
        "rejilla": "#2b3440",
        "escala": ["#16202b", "#1f4664", "#2f6d9c", "#5fa3d3", "#b9dcf2"],
    },
}

# Variables de entrada del modelo (mismas columnas que espera el API).
# tipo: "continua" -> slider (campo numérico en la matriz),
#       "conteo" -> campo numérico con flechas,
#       "binaria" -> lista Sí/No,
#       "derivada" -> se calcula de la tienda, el producto o el mes.
# rango: rango observado en el entrenamiento (percentil 0.1 a 99.9
# en las variables con colas extremas). Los rezagos del par se acotan
# a [0, 20] dentro del pipeline, igual que el objetivo.
# mediana: valor inicial típico cuando se ingresan a mano.
VARIABLES: dict[str, dict] = {
    "cnt_lag_1": {
        "etiqueta": "Ventas del par hace 1 mes",
        "seccion": "historial",
        "tipo": "continua",
        "rango": (0.0, 20.0),
        "paso": 1.0,
        "puede_faltar": True,
        "mediana": 0.0,
    },
    "cnt_lag_2": {
        "etiqueta": "Ventas del par hace 2 meses",
        "seccion": "historial",
        "tipo": "continua",
        "rango": (0.0, 20.0),
        "paso": 1.0,
        "puede_faltar": True,
        "mediana": 0.0,
    },
    "cnt_lag_3": {
        "etiqueta": "Ventas del par hace 3 meses",
        "seccion": "historial",
        "tipo": "continua",
        "rango": (0.0, 20.0),
        "paso": 1.0,
        "puede_faltar": True,
        "mediana": 0.0,
    },
    "cnt_lag_12": {
        "etiqueta": "Ventas del par hace 12 meses",
        "seccion": "historial",
        "tipo": "continua",
        "rango": (0.0, 20.0),
        "paso": 1.0,
        "puede_faltar": True,
        "mediana": 0.0,
    },
    "months_since_last_sale": {
        "etiqueta": "Meses desde la última venta del par",
        "seccion": "historial",
        "tipo": "conteo",
        "rango": (1, 34),
        "paso": 1,
        "puede_faltar": True,
        "mediana": 3,
    },
    "item_mean_lag_1": {
        "etiqueta": "Venta promedio del producto por tienda",
        "seccion": "mes_anterior",
        "tipo": "continua",
        "rango": (0.0, 16.0),
        "paso": 0.01,
        "puede_faltar": True,
        "mediana": 0.08,
    },
    "shop_mean_lag_1": {
        "etiqueta": "Venta promedio por producto de la tienda",
        "seccion": "mes_anterior",
        "tipo": "continua",
        "rango": (0.0, 2.2),
        "paso": 0.01,
        "puede_faltar": True,
        "mediana": 0.26,
    },
    "cat_mean_lag_1": {
        "etiqueta": "Venta promedio de la categoría",
        "seccion": "mes_anterior",
        "tipo": "continua",
        "rango": (0.0, 5.0),
        "paso": 0.01,
        "puede_faltar": True,
        "mediana": 0.22,
    },
    "shop_cat_mean_lag_1": {
        "etiqueta": "Venta promedio de la categoría en la tienda",
        "seccion": "mes_anterior",
        "tipo": "continua",
        "rango": (0.0, 7.5),
        "paso": 0.01,
        "puede_faltar": True,
        "mediana": 0.15,
    },
    "item_price_last": {
        "etiqueta": "Último precio conocido (RUB)",
        "seccion": "precio",
        "tipo": "continua",
        "rango": (0.0, 16500.0),
        "paso": 1.0,
        "puede_faltar": True,
        "mediana": 299.0,
    },
    "is_new_item": {
        "etiqueta": "Producto nuevo (sin ventas previas)",
        "seccion": "precio",
        "tipo": "binaria",
        "puede_faltar": False,
        "mediana": 0,
    },
    "item_age": {
        "etiqueta": "Meses desde la primera venta del producto",
        "seccion": "precio",
        "tipo": "conteo",
        "rango": (0, 34),
        "paso": 1,
        "puede_faltar": False,
        "mediana": 8,
    },
}

# Variables que se calculan de la selección y siempre son coherentes.
VARIABLES_DERIVADAS: dict[str, str] = {
    "item_category_id": "Categoría",
    "item_type": "Tipo de producto",
    "city": "Ciudad de la tienda",
    "month": "Mes del año",
    "days_in_month": "Días del mes",
}

SECCIONES: dict[str, str] = {
    "tienda_producto": "Tienda y producto",
    "mes": "Mes a predecir",
    "historial": "Historial de ventas del par",
    "mes_anterior": "Ventas del mes anterior",
    "precio": "Precio y ciclo de vida del producto",
}

# Código explícito para la opción nula en listas (se envía como null).
NO_DISPONIBLE: str = "NA"
ETIQUETA_NO_DISPONIBLE: str = "No disponible"
