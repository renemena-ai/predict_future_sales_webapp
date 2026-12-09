"""Genera los archivos ligeros de data/ a partir de los CSV de Kaggle.

sales_train.csv pesa más de 100 MB y no se sube al repositorio. Este
script aplica la misma limpieza del EDA (Proyecto 1) y guarda solo lo
que la web app necesita: ventas mensuales por tienda y producto,
precios mensuales y los catálogos con nombres en español.

Uso:
    python scripts/generar_datos.py ruta/a/data/raw
"""

import sys
from pathlib import Path

import pandas as pd

DESTINO: Path = Path(__file__).resolve().parents[1] / "data"

# Limpieza del EDA (Proyecto 1, secciones 4 y 7.c).
MAPEO_TIENDAS: dict[int, int] = {0: 57, 1: 58, 11: 10}
PRECIO_MAXIMO: float = 100_000
UNIDADES_DIARIAS_MAXIMAS: float = 1_000

CATEGORIAS_ES: dict[int, str] = {
    0: "PC - Audífonos y auriculares",
    1: "Accesorios - PS2",
    2: "Accesorios - PS3",
    3: "Accesorios - PS4",
    4: "Accesorios - PSP",
    5: "Accesorios - PSVita",
    6: "Accesorios - XBOX 360",
    7: "Accesorios - XBOX ONE",
    8: "Boletos (digital)",
    9: "Envío de productos",
    10: "Consolas - PS2",
    11: "Consolas - PS3",
    12: "Consolas - PS4",
    13: "Consolas - PSP",
    14: "Consolas - PSVita",
    15: "Consolas - XBOX 360",
    16: "Consolas - XBOX ONE",
    17: "Consolas - Otras",
    18: "Videojuegos - PS2",
    19: "Videojuegos - PS3",
    20: "Videojuegos - PS4",
    21: "Videojuegos - PSP",
    22: "Videojuegos - PSVita",
    23: "Videojuegos - XBOX 360",
    24: "Videojuegos - XBOX ONE",
    25: "Videojuegos - Accesorios para juegos",
    26: "Videojuegos Android - Digital",
    27: "Videojuegos MAC - Digital",
    28: "Videojuegos PC - Ediciones adicionales",
    29: "Videojuegos PC - Ediciones de colección",
    30: "Videojuegos PC - Ediciones estándar",
    31: "Videojuegos PC - Digital",
    32: "Tarjetas de pago (cine, música, juegos)",
    33: "Tarjetas de pago - Live!",
    34: "Tarjetas de pago - Live! (digital)",
    35: "Tarjetas de pago - PSN",
    36: "Tarjetas de pago - Windows (digital)",
    37: "Cine - Blu-Ray",
    38: "Cine - Blu-Ray 3D",
    39: "Cine - Blu-Ray 4K",
    40: "Cine - DVD",
    41: "Cine - De colección",
    42: "Libros - Artbooks y enciclopedias",
    43: "Libros - Audiolibros",
    44: "Libros - Audiolibros (digital)",
    45: "Libros - Audiolibros 1C",
    46: "Libros - Negocios",
    47: "Libros - Cómics y manga",
    48: "Libros - Computación",
    49: "Libros - Material didáctico 1C",
    50: "Libros - Postales",
    51: "Libros - Divulgación",
    52: "Libros - Guías de viaje",
    53: "Libros - Ficción",
    54: "Libros - Digital",
    55: "Música - CD de producción local",
    56: "Música - CD de sello",
    57: "Música - MP3",
    58: "Música - Vinilo",
    59: "Música - Video musical",
    60: "Música - Ediciones de regalo",
    61: "Regalos - Artículos promocionales",
    62: "Regalos - Gadgets, robots y deporte",
    63: "Regalos - Peluches",
    64: "Regalos - Juegos de mesa",
    65: "Regalos - Juegos de mesa (compactos)",
    66: "Regalos - Tarjetas y stickers",
    67: "Regalos - Juegos educativos",
    68: "Regalos - Certificados y servicios",
    69: "Regalos - Souvenirs",
    70: "Regalos - Souvenirs (colgantes)",
    71: "Regalos - Bolsas, álbumes y mousepads",
    72: "Regalos - Figuras",
    73: "Software - 1C:Enterprise 8",
    74: "Software - MAC (digital)",
    75: "Software - Hogar y oficina",
    76: "Software - Hogar y oficina (digital)",
    77: "Software - Educativo",
    78: "Software - Educativo (digital)",
    79: "Servicios internos",
    80: "Servicios internos - Boletos",
    81: "Medios vírgenes (en bobina)",
    82: "Medios vírgenes (por unidad)",
    83: "Baterías",
}

# Mismo mapeo tipo -> familia que el Mapper del pipeline.
FAMILIAS: dict[str, str] = {
    "Игры": "Videojuegos",
    "Игры PC": "Videojuegos",
    "Игры Android": "Videojuegos",
    "Игры MAC": "Videojuegos",
    "Игровые консоли": "Consolas",
    "Аксессуары": "Accesorios",
    "PC": "Accesorios",
    "Кино": "Cine",
    "Музыка": "Música",
    "Книги": "Libros",
    "Подарки": "Regalos",
    "Программы": "Software",
    "Карты оплаты": "Tarjetas de pago",
    "Карты оплаты (Кино, Музыка, Игры)": "Tarjetas de pago",
    "Билеты (Цифра)": "Servicios",
    "Служебные": "Servicios",
    "Доставка товара": "Servicios",
    "Чистые носители (шпиль)": "Consumibles",
    "Чистые носители (штучные)": "Consumibles",
    "Элементы питания": "Consumibles",
}

CIUDADES_ES: dict[str, str] = {
    "Адыгея": "Adiguesia",
    "Балашиха": "Balashija",
    "Волжский": "Volzhski",
    "Вологда": "Vólogda",
    "Воронеж": "Vorónezh",
    "Жуковский": "Zhukovski",
    "Казань": "Kazán",
    "Калуга": "Kaluga",
    "Коломна": "Kolomna",
    "Красноярск": "Krasnoyarsk",
    "Курск": "Kursk",
    "Москва": "Moscú",
    "Мытищи": "Mytishchi",
    "Н.Новгород": "Nizhni Nóvgorod",
    "Новосибирск": "Novosibirsk",
    "Омск": "Omsk",
    "РостовНаДону": "Rostov del Don",
    "СПб": "San Petersburgo",
    "Самара": "Samara",
    "Сергиев": "Sérguiev Posad",
    "Сургут": "Surgut",
    "Томск": "Tomsk",
    "Тюмень": "Tiumén",
    "Уфа": "Ufá",
    "Химки": "Jimki",
    "Чехов": "Chéjov",
    "Якутск": "Yakutsk",
    "Ярославль": "Yaroslavl",
}

TIENDAS_SIN_CIUDAD: tuple[str, ...] = (
    "Выездная",
    "Интернет-магазин",
    "Цифровой",
)


def limpiar_ventas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Aplica la limpieza del EDA a sales_train.csv.

    Args:
        ventas: contenido original de sales_train.csv.

    Returns:
        Ventas sin duplicados, sin precio inválido, con las tiendas
        repetidas unificadas y sin las 3 transacciones extremas.
    """
    df = ventas.copy()
    for idx in df.index[df["item_price"] <= 0]:
        mismo_par = (
            (df["item_id"] == df.at[idx, "item_id"])
            & (df["shop_id"] == df.at[idx, "shop_id"])
            & (df["item_price"] > 0)
        )
        df.at[idx, "item_price"] = df.loc[mismo_par, "item_price"].median()
    df = df.drop_duplicates()
    df["shop_id"] = df["shop_id"].replace(MAPEO_TIENDAS)
    extremos = (df["item_price"] > PRECIO_MAXIMO) | (
        df["item_cnt_day"] >= UNIDADES_DIARIAS_MAXIMAS
    )
    return df.loc[~extremos].reset_index(drop=True)


def generar(carpeta_raw: Path) -> None:
    """Lee los CSV originales y escribe los archivos de data/.

    Args:
        carpeta_raw: carpeta con los CSV de la competencia de Kaggle.
    """
    ventas = limpiar_ventas(pd.read_csv(carpeta_raw / "sales_train.csv"))
    productos = pd.read_csv(carpeta_raw / "items.csv")
    categorias = pd.read_csv(carpeta_raw / "item_categories.csv")
    tiendas = pd.read_csv(carpeta_raw / "shops.csv")
    test = pd.read_csv(carpeta_raw / "test.csv")

    ventas["item_category_id"] = ventas["item_id"].map(
        productos.set_index("item_id")["item_category_id"]
    )
    ventas["ingresos"] = ventas["item_price"] * ventas["item_cnt_day"]
    ventas["hubo_venta"] = ventas["item_cnt_day"] > 0
    llaves = ["date_block_num", "shop_id", "item_id", "item_category_id"]
    mensuales = (
        ventas.groupby(llaves, as_index=False)
        .agg(
            unidades=("item_cnt_day", "sum"),
            ingresos=("ingresos", "sum"),
            hubo_venta=("hubo_venta", "any"),
        )
        .astype(
            {
                "date_block_num": "int8",
                "shop_id": "int8",
                "item_id": "int16",
                "item_category_id": "int8",
                "unidades": "float32",
                "ingresos": "float32",
            }
        )
    )
    mensuales.to_parquet(DESTINO / "ventas_mensuales.parquet", index=False)

    precios = (
        ventas.groupby(["item_id", "date_block_num"], as_index=False)[
            "item_price"
        ]
        .mean()
        .rename(columns={"item_price": "precio_promedio"})
        .astype({"item_id": "int16", "date_block_num": "int8"})
    )
    precios.to_parquet(DESTINO / "precios_mensuales.parquet", index=False)

    nombres = tiendas["shop_name"].str.replace("!", "", regex=False)
    ciudad = nombres.str.strip().str.split().str[0]
    ciudad = ciudad.where(~nombres.str.strip().str.startswith(
        TIENDAS_SIN_CIUDAD
    ))
    catalogo_tiendas = pd.DataFrame(
        {
            "shop_id": tiendas["shop_id"],
            "nombre": tiendas["shop_name"],
            "ciudad": ciudad,
            "ciudad_es": ciudad.map(CIUDADES_ES).fillna("Sin ciudad"),
            "en_test": tiendas["shop_id"].isin(test["shop_id"]),
        }
    )
    catalogo_tiendas = catalogo_tiendas[
        ~catalogo_tiendas["shop_id"].isin(MAPEO_TIENDAS)
    ]
    catalogo_tiendas.to_csv(DESTINO / "tiendas.csv", index=False)

    tipo = categorias["item_category_name"].str.split(" - ").str[0]
    catalogo_categorias = pd.DataFrame(
        {
            "item_category_id": categorias["item_category_id"],
            "nombre_original": categorias["item_category_name"],
            "categoria": categorias["item_category_id"].map(CATEGORIAS_ES),
            "item_type": tipo.str.strip(),
            "familia": tipo.str.strip().map(FAMILIAS),
        }
    )
    catalogo_categorias.to_csv(DESTINO / "categorias.csv", index=False)

    productos.rename(columns={"item_name": "nombre"}).to_parquet(
        DESTINO / "productos.parquet", index=False
    )
    test[["shop_id", "item_id"]].to_parquet(
        DESTINO / "pares_test.parquet", index=False
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python scripts/generar_datos.py ruta/a/data/raw")
    generar(Path(sys.argv[1]))
    print(f"Archivos generados en {DESTINO}")
