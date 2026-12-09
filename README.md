# Web app · Predict Future Sales

Web app de Streamlit para el equipo de negocio de 1C Company. Tiene dos secciones:

- **Dashboard:** analítica de las ventas históricas (enero de 2013 a octubre de 2015). Funciona **sin el API**.
- **Predicción:** estima las ventas mensuales (`item_cnt_month`) de una o varias combinaciones tienda-producto llamando al API ([predict_future_sales_api](https://github.com/renemena-ai/predict_future_sales_api)). La web app **no carga el modelo**; solo lo usa a través del API.

## Estructura

```
predict_future_sales_webapp/
├── app.py                    # Entrada: configuración de página, menú y vista activa
├── .streamlit/config.toml    # Tema claro y oscuro
├── core/config.py            # Rutas, URL del API, menú, nombres en español, variables
├── services/
│   ├── data.py               # Carga de datos (con caché), filtros, agregaciones e historial
│   ├── api.py                # Cliente HTTP del API y manejo de errores
│   └── validacion.py         # Reglas de coherencia entre variables
├── components/               # Menú, filtros, KPIs, gráficas, tabla, formulario, matriz, modales
├── views/
│   ├── dashboard.py          # Vista Dashboard
│   └── prediccion.py         # Vista Predicción (una o varias combinaciones)
├── data/                     # Datos agregados y ligeros (9.6 MB)
├── scripts/generar_datos.py  # Genera data/ desde los CSV de Kaggle
└── requirements.txt
```

Regla de capas: `views/` arma la pantalla, `components/` dibuja piezas reutilizables, `services/` obtiene datos (archivo o API) sin dibujar nada y `core/` guarda la configuración.

## Cómo ejecutarla

Requiere **Python 3.14.6**.

```bash
git clone https://github.com/renemena-ai/predict_future_sales_webapp.git
cd predict_future_sales_webapp
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py             # http://localhost:8501
```

Para la sección **Predicción**, el API debe estar corriendo en otra terminal:

```bash
cd predict_future_sales_api
uvicorn app.main:app --reload    # http://127.0.0.1:8000
```

### URL del API

Por defecto la web app usa `http://127.0.0.1:8000`. Se cambia con la variable de entorno `SALES_API_URL` (o en `core/config.py`):

```bash
SALES_API_URL=http://otro-servidor:8000 streamlit run app.py
# Windows PowerShell: $env:SALES_API_URL="http://otro-servidor:8000"; streamlit run app.py
```

## Datos del Dashboard

`sales_train.csv` pesa más de 100 MB y **no se sube** al repositorio. La carpeta `data/` contiene archivos agregados y ligeros que se cargan con `@st.cache_data`:

| Archivo | Contenido |
|---|---|
| `ventas_mensuales.parquet` | Unidades e ingresos por mes, tienda y producto (con su categoría) |
| `precios_mensuales.parquet` | Precio promedio de cada producto por mes |
| `tiendas.csv` | ID, nombre original (ruso), ciudad en ruso y en español, y si está en test |
| `categorias.csv` | ID, nombre original, nombre en español, tipo de producto y familia |
| `productos.parquet` | ID, nombre original y categoría de cada producto |
| `pares_test.parquet` | Pares tienda-producto del archivo de test de Kaggle |

Los archivos se generan con la misma limpieza del EDA: el precio no positivo se reemplaza por la mediana del par, se quitan duplicados, se unifican las tiendas repetidas (0→57, 1→58, 11→10) y se quitan las transacciones extremas:

```bash
python scripts/generar_datos.py ruta/a/la/carpeta/con/los/csv/de/kaggle
```

## Dashboard

- **Filtros** en una fila arriba: tiendas (selección múltiple), categorías (selección múltiple) y rango de meses.
- **KPIs:** unidades vendidas, ingresos, ventas mensuales promedio y tienda con más ventas. Con filtros activos, cada KPI muestra su variación porcentual contra el total.
- **Gráficas** a todo el ancho: evolución mensual, ventas por tienda (ordenadas), top 15 categorías y top 15 productos, mapa de calor tienda por mes y estacionalidad (unidades e ingresos en dos paneles, sin doble eje).
- **Tabla desplegable** con los datos filtrados.
- Columnas y categorías en español; los nombres de tienda y producto (en ruso) se muestran junto con su ID.

## Predicción

### Decisión: el historial se calcula automáticamente

El modelo usa 18 variables, y 12 de ellas describen el pasado del par (ventas de hace 1, 2, 3 y 12 meses, promedios del mes anterior, último precio, antigüedad del producto, meses desde la última venta). Pedirlas a mano obliga al usuario a calcularlas y facilita combinaciones imposibles.

Por eso, **por defecto la web app calcula esas variables desde el histórico** según la tienda, el producto y el mes elegidos (`services/data.py`, función `calcular_variables`). El cálculo reproduce exactamente la construcción de variables del proyecto de investigación: se comparó contra la tabla de entrenamiento en 6,280 filas de los meses 1 a 34 y las 18 columnas coinciden.

El interruptor **"Calcular el historial desde las ventas registradas"** permite desactivarlo y escribir los valores a mano (por ejemplo, para simular escenarios). En ese modo los controles parten de valores típicos (mediana de cada variable) y se aplican las validaciones de coherencia.

### Una combinación

Formulario con todas las variables del modelo, agrupadas en secciones plegables: tienda y producto, mes a predecir, historial de ventas del par, ventas del mes anterior, precio y ciclo de vida del producto.

| Tipo de variable | Control |
|---|---|
| Continua (ventas previas, promedios, precio) | Slider con el rango observado en los datos |
| Conteo (meses desde la primera y la última venta) | Campo numérico con flechas |
| Categórica o identificador (tienda, producto, mes, producto nuevo) | Lista desplegable con búsqueda; muestra el nombre y envía el ID |
| Derivada (categoría, tipo de producto, ciudad, mes del año, días del mes) | Se calcula de la selección y se muestra bloqueada |

- Valores iniciales de una combinación típica: la tienda y el producto con más ventas del histórico (tienda 31 y producto 20949) y noviembre de 2015, el mes que pide la competencia.
- Las variables que pueden no existir tienen la opción **No disponible**, que se envía como `null` (el pipeline la imputa).
- El botón **Predecir** llama a `/predict_one_row` y abre un modal con la predicción (unidades), la fecha y hora en formato `dd/mm/aaaa - HH:mm:ss` y el UUID de la solicitud.

### Varias combinaciones

- Matriz donde cada fila es una variable y cada columna es un par ("Par 1", "Par 2", ...), con las mismas secciones plegables.
- Las variables continuas usan campo numérico (un slider no cabe en una columna angosta). Una celda vacía equivale a **No disponible**.
- Botones **+ Agregar par** (agrega un par típico al final) y **- Quitar par** (quita el último), de 1 a 8 pares.
- El botón **Predecir n pares** llama a `/predict_multiple_rows` y abre un modal con una tabla: par, tienda, producto, mes, predicción, fecha, UUID y, si lo hay, el error de cada fila.

### Validaciones de coherencia

El API no valida la coherencia entre columnas, así que la web app evita las combinaciones imposibles (`services/validacion.py`). Con el historial automático todas las variables son coherentes por construcción. Con valores manuales, el botón Predecir se bloquea y se explica el motivo si:

- Las tiendas son solo las 42 del archivo de test y las variables derivadas (categoría, tipo, ciudad, mes del año, días del mes) no se editan.
- Un rezago anterior a enero de 2013 queda forzado a No disponible (por ejemplo, `cnt_lag_12` al predecir antes de enero de 2014).
- Un producto nuevo debe tener 0 meses desde su primera venta, ninguna venta previa y la última venta como No disponible.
- Un producto que no es nuevo debe tener al menos 1 mes desde su primera venta.
- Los meses desde la primera o la última venta no pueden superar los meses transcurridos desde enero de 2013.
- La última venta en la tienda no puede ser anterior a la primera venta del producto.
- Si hubo ventas hace k meses, la última venta fue hace como máximo k meses.

Estas reglas se probaron contra 300,000 filas de la tabla de entrenamiento sin marcar ninguna como incoherente.

### Manejo de errores

| Caso | Mensaje |
|---|---|
| El API no está corriendo | No se pudo conectar con el API en ... Verifica que esté corriendo. |
| El API tardó más de 20 segundos | El API tardó más de 20 segundos en responder. Intenta de nuevo en un momento. |
| El API rechazó los datos (422) | El API rechazó los datos (422): columna y motivo de cada error. |

## Identidad visual

Paleta sobria de azul petróleo con acento cobre, definida en `.streamlit/config.toml` con tema claro (`[theme.light]`) y oscuro (`[theme.dark]`). El tema se cambia en el menú de Streamlit (⋮ → Settings). Las gráficas leen el tema activo (`st.context.theme.type`) y usan la paleta correspondiente de `core/config.py`.

## Notas técnicas

- **Caché:** los datos se leen con `@st.cache_data` y el historial para las predicciones se arma una sola vez con `@st.cache_resource` (menos de 1 segundo).
- **Tipos serializables:** los valores de numpy se convierten a `int` o `float` de Python antes de enviarlos; los `NaN` se envían como `null`.
- **Fechas:** el API responde `YYYY-MM-DD HH:MM:SS` y la web app muestra `dd/mm/aaaa - HH:mm:ss` con `datetime.strptime` y `strftime`.
- **pyarrow:** `st.dataframe` lo requiere. Si falla con `Symbol not found ... protobuf`, reinstalarlo con `pip install --force-reinstall --no-deps pyarrow`.
