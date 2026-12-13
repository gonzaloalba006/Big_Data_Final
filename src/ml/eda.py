
import pandas as pd
from src.db.database import conectar_bd

RUTA_INFORME = "data/processed/eda_report.md"

COL_NUMERICAS = [
    "Age",
    "Annual_Income_USD",
    "Daily_Commute_km",
    "Number_of_Cars_Owned",
    "Charging_Stations_Near_Home",
    "Charging_Stations_Near_Work",
    "Environmental_Concern_Level",
]

COL_CATEGORICAS = [
    "Gender",
    "City_Type",
    "Current_Car_Type",
    "Home_Charging_Possible",
    "Subsidy_Available",
    "Range_Anxiety_Level",
]


def ejecutar_eda():
    """Realiza un análisis exploratorio de datos (EDA) sobre la tabla 'clients' de SQLite y genera un informe en Markdown."""

    conexion = conectar_bd()
    # Llamamos a 'pd.read_sql_query()' para ejecutar una consulta SQL y devolver el resultado como DataFrame 'df'
    df = pd.read_sql_query("SELECT * FROM clients", conexion)
    # Cerramos la conexión a SQLite porque todos los datos ya están cargados en memoria dentro de 'df'
    conexion.close()

    # devuelve una tupla (num_filas, num_columnas)
    print(f"Dimensiones del dataset: {df.shape}")
    print("\n--- Nulos por columna ---")
    print(df.isnull().sum())

    print("\n--- Estadísticas numéricas ---")
    # Seleccionamos solo las columnas numéricas (df[COL_NUMERICAS]), calculamos media/min/max/cuartiles con '.describe()'
    resumen_num = df[COL_NUMERICAS].describe().round(2)
    print(resumen_num)

    print("\n--- Porcentaje de valores divisibles por 10 ---")
    for col in COL_NUMERICAS:
        # El operador módulo '%' devuelve el resto de dividir entre 10; '== 0' genera True/False;
        # '.mean()' calcula la proporción de True (entre 0 y 1) y multiplicamos por 100 para obtener el porcentaje
        porcentaje = ((df[col] % 10) == 0).mean() * 100
        print(f"  {col}: {porcentaje:.2f}%")

    print("\n--- Distribución de Will_Buy_EV ---")
    print(df["Will_Buy_EV"].value_counts())

    # 4. Creamos columnas auxiliares binarias (1 si es "Yes", 0 si es "No") usando '.astype(int)'
    # Esto nos permite calcular promedios (tasas de conversión) y correlaciones numéricas
    df["compra_bin"] = (df["Will_Buy_EV"] == "Yes").astype(int)
    # Convertimos también 'Subsidy_Available' a 1/0 para medir su correlación con la compra
    df["subsidio_bin"] = (df["Subsidy_Available"] == "Yes").astype(int)

    print("\n--- Tasa de compra (%) por Subsidio ---")
    # '.groupby("Subsidy_Available")' agrupa las filas en "Yes" y "No"; '["compra_bin"].mean()' saca la media de 1s y 0s
    tasa_subsidio = df.groupby("Subsidy_Available")["compra_bin"].mean() * 100
    # Mostramos las tasas redondeadas a 2 decimales
    print(tasa_subsidio.round(2))

    # 5. Calculamos la matriz de correlaciones de Pearson (como en el Taller 8)
    # Sumamos la lista COL_NUMERICAS + ["subsidio_bin", "compra_bin"] para unir ambas listas y llamar a '.corr()'
    correlaciones = df[COL_NUMERICAS + ["subsidio_bin", "compra_bin"]].corr()
    # Mostramos solo la columna 'compra_bin' de la matriz de correlaciones redondeada a 4 decimales
    print("\n--- Correlación con compra_bin (Will_Buy_EV) ---")
    print(correlaciones["compra_bin"].round(4))

    # Construimos una lista de cadenas de texto ('lineas') que formarán el archivo Markdown del informe
    lineas = [
        # Título principal en Markdown
        "# Informe EDA — Comprensión de los Datos (CRISP-DM)",
        # Línea en blanco
        "",
        # Total de filas formateado con separador de miles (':,')
        f"- **Filas totales:** {len(df):,}",
        # Total de columnas sacado de df.shape[1]
        f"- **Columnas totales:** {df.shape[1]}",
        # Suma total de nulos en toda la tabla convertida a entero con 'int()'
        f"- **Nulos totales:** {int(df.isnull().sum().sum())}",
        "",
        # Subtítulo de la distribución del objetivo
        "## Distribución de Will_Buy_EV",
        # Apertura de bloque de texto plano en Markdown
        "```text",
        # Convertimos el resultado de value_counts() a texto alineado llamando a '.to_string()'
        df["Will_Buy_EV"].value_counts().to_string(),
        # Cierre del bloque de texto
        "```",
        "",
        # Subtítulo de estadísticas numéricas
        "## Estadísticas numéricas (escala original)",
        "```text",
        # Convertimos la tabla de estadísticas a texto con '.to_string()'
        resumen_num.to_string(),
        "```",
        "",
        # Subtítulo de correlaciones
        "## Correlación con Will_Buy_EV y Subsidy_Available",
        "```text",
        # Seleccionamos las columnas de correlación objetivo y subsidio redondeadas a 4 decimales y pasadas a texto
        correlaciones[["compra_bin", "subsidio_bin"]].round(4).to_string(),
        "```",
    ]

    # Abrimos el archivo RUTA_INFORME en modo escritura ("w") con codificación UTF-8 usando 'with open(...) as f:'
    # El bloque 'with' garantiza que el archivo se cierre automáticamente al terminar de escribir
    with open(RUTA_INFORME, "w", encoding="utf-8") as f:
        # Unimos todos los elementos de la lista 'lineas' con saltos de línea ('\n'.join) y lo escribimos con '.write()'
        f.write("\n".join(lineas))

    # Confirmamos en consola dónde se ha guardado el informe
    print(f"\nInforme guardado en: {RUTA_INFORME}")


# Si ejecutamos este archivo directamente ('uv run python -m src.ml.eda'), llamamos a 'ejecutar_eda()'
if __name__ == "__main__":
    ejecutar_eda()
