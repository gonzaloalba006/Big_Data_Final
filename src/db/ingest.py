import time
import pandas as pd
from src.db.database import (
    RUTA_EXCEL,
    conectar_bd,
    crear_tablas,
    insertar_empleados_iniciales,
)


def cargar_excel_a_sqlite():

    inicio = time.time()
    print(f"Leyendo fichero Excel: {RUTA_EXCEL} ...")

    df = pd.read_excel(RUTA_EXCEL)
    # Añadimos una nueva columna 'source' al DataFrame 'df' y asignamos el texto "original" a todas sus filas
    df["source"] = "original"
    print(f"Filas leídas del Excel: {len(df)}")

    crear_tablas()
    conexion = conectar_bd()
    
    # if_exists="replace" recrea la tabla si ya existía, index=False evita guardar el índice de pandas,
    # y chunksize=20000 inserta en bloques de 20.000 filas para optimizar el uso de memoria RAM
    df.to_sql("clients", conexion, if_exists="replace", index=False, chunksize=20000)

    cursor = conexion.cursor()
    # Creamos un índice SQLite sobre la columna 'Will_Buy_EV' para acelerar filtros y agrupaciones por objetivo
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_will_buy ON clients(Will_Buy_EV)")
    # Creamos un índice sobre 'City_Type' para acelerar consultas filtradas por tipo de ciudad
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_city ON clients(City_Type)")
    # Creamos un índice sobre 'Current_Car_Type' para acelerar filtros por tipo de vehículo actual
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_car ON clients(Current_Car_Type)")
    # Creamos un índice sobre 'Subsidy_Available' para acelerar consultas según elegibilidad de subsidio
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_subsidy ON clients(Subsidy_Available)")

    conexion.commit()
    conexion.close()

    # Llamamos a 'insertar_empleados_iniciales()' para sembrar los 4 usuarios base si aún no existen
    insertar_empleados_iniciales()

    segundos = round(time.time() - inicio, 2)
    print(f"Ingesta completada en {segundos} segundos.")


# Comprobación estándar de Python: este bloque solo se ejecuta si lanzamos el archivo directamente
# (por ejemplo con 'uv run python -m src.db.ingest'), y NO si otro archivo lo importa
if __name__ == "__main__":
    cargar_excel_a_sqlite()
