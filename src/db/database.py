import os
import sqlite3

RUTA_EXCEL = "data/raw/Proyecto_Final.xlsx"
RUTA_BD = "data/processed/ev_dealership.db"

#Lista de tuplas con los 4 empleados iniciales del concesionario, cada tupla contiene: (código, nombre, departamento, rol, puede_usar_modelo, puede_gestionar_permisos, activo)
EMPLEADOS_INICIALES = [
    ("GER-001", "Carlos Mendoza", "Gerencia", "Gerente", 1, 1, 1),
    ("VEN-001", "Laura Gómez", "Ventas", "Comercial", 1, 0, 1),
    ("RRH-001", "Elena Ruiz", "RRHH", "Responsable RRHH", 0, 1, 1),
    ("TAL-001", "Javier López", "Taller", "Mecánico", 0, 0, 1),
]


def conectar_bd():
    """Abre y devuelve una conexión a la base de datos SQLite."""
    # crea la carpeta si no existe, para que no falle al intentar crear el fichero .db dentro de ella
    os.makedirs("data/processed", exist_ok=True)
    #llamamos a connect de sqlite, abre o crea el fichero .db y devuelve un objeto de conexión
    conexion = sqlite3.connect(RUTA_BD)
    # Asignamos la clase 'sqlite3.Row' al atributo 'row_factory' del objeto 'conexion'
    # Esto hace que cada fila devuelta por SQLite se comporte como un diccionario accesible por nombre de columna
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tablas():
    """Crea las tres tablas del proyecto si todavía no existen."""
    # llamamos a la funcion
    conexion = conectar_bd()
    # Llamamos al método '.cursor()' del objeto 'conexion' para obtener un cursor que pueda ejecutar sentencias SQL
    cursor = conexion.cursor()

    # Llamamos al método '.execute()' del objeto 'cursor' pasándole una cadena multilínea con SQL
    # CREATE TABLE IF NOT EXISTS crea la tabla 'clients' solo si aún no existe en el fichero .db
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            -- Identificador único de cada cliente (clave primaria entera)
            id INTEGER PRIMARY KEY,
            -- Edad del cliente (número entero)
            Age INTEGER,
            -- Ingresos anuales en dólares (número decimal REAL; viene multiplicado por 10 en el Excel original)
            Annual_Income_USD REAL,
            -- Kilómetros de trayecto diario (número decimal REAL; viene multiplicado por 10 en el Excel original)
            Daily_Commute_km REAL,
            -- Número de coches que ya posee el cliente (entero)
            Number_of_Cars_Owned INTEGER,
            -- Número de estaciones de carga cerca de casa (entero)
            Charging_Stations_Near_Home INTEGER,
            -- Número de estaciones de carga cerca del trabajo (entero)
            Charging_Stations_Near_Work INTEGER,
            -- Nivel de conciencia ambiental (entero; viene multiplicado por 10: 10, 20, 30, 40, 50)
            Environmental_Concern_Level INTEGER,
            -- Género del cliente (cadena de texto: Male, Female, Other)
            Gender TEXT,
            -- Tipo de entorno o ciudad (texto: Urban, Suburban, Rural)
            City_Type TEXT,
            -- Tipo de coche actual (texto: Sedan, SUV, Hatchback, Truck)
            Current_Car_Type TEXT,
            -- Si puede cargar el coche en casa (texto: Yes o No)
            Home_Charging_Possible TEXT,
            -- Si dispone de subsidio (texto: Yes o No)
            Subsidy_Available TEXT,
            -- Nivel de ansiedad por autonomía (texto: Low, Medium, High)
            Range_Anxiety_Level TEXT,
            -- Variable objetivo: si comprará un vehículo eléctrico (texto: Yes o No)
            Will_Buy_EV TEXT,
            -- Origen del registro: 'original' (Excel) o 'dealership' (confirmado desde el concesionario)
            source TEXT DEFAULT 'original'
        )
    """)

    # Ejecutamos una segunda sentencia SQL para crear la tabla 'employees' (control de permisos RBAC)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            -- Clave primaria entera que SQLite incrementa automáticamente (1, 2, 3...)
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            -- Código único del empleado (UNIQUE impide duplicados y NOT NULL impide dejarlo vacío)
            employee_code TEXT UNIQUE NOT NULL,
            -- Nombre completo del empleado (texto obligatorio)
            full_name TEXT NOT NULL,
            -- Departamento al que pertenece: Gerencia, Ventas, RRHH o Taller
            department TEXT NOT NULL,
            -- Puesto o cargo del empleado
            role TEXT NOT NULL,
            -- Permiso para usar el modelo predictivo (0 = No, 1 = Sí; por defecto 0)
            can_use_model INTEGER NOT NULL DEFAULT 0,
            -- Permiso para gestionar la tabla de empleados y permisos (0 = No, 1 = Sí; por defecto 0)
            can_manage_permissions INTEGER NOT NULL DEFAULT 0,
            -- Indica si el empleado está activo en la empresa (1 = activo por defecto)
            active INTEGER NOT NULL DEFAULT 1,
            -- Fecha y hora automática de creación del registro en SQLite
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Ejecutamos una tercera sentencia SQL para crear la tabla 'predictions_log' (historial de predicciones)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions_log (
            -- Identificador autoincremental de cada predicción
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            -- Identificador del cliente en la tabla 'clients' una vez se confirma la compra real
            client_id INTEGER,
            -- Código del empleado que realizó la predicción
            employee_code TEXT,
            -- Resultado predicho por la IA ('Yes' o 'No')
            predicted_will_buy TEXT,
            -- Probabilidad decimal estimada de que compre un EV (entre 0.0 y 1.0)
            probability_yes REAL,
            -- Resultado de la regla de negocio transparente de subsidio ('Yes' o 'No')
            calculated_subsidy TEXT,
            -- Tipo de cambio USD -> EUR usado en el momento de la predicción
            exchange_rate_usd_eur REAL,
            -- Precio de la luz (€/kWh) usado en el momento de la predicción
            electricity_price_eur_kwh REAL,
            -- Ahorro anual estimado en euros del EV frente a gasolina
            estimated_annual_savings_eur REAL,
            -- Confirmación posterior del comercial sobre si finalmente compró o no ('Yes', 'No' o NULL)
            confirmed_will_buy TEXT,
            -- Texto en formato JSON con las 13 características del cliente para poder pasarlo a 'clients' al confirmar
            features_json TEXT,
            -- Marca temporal automática de cuándo se realizó la predicción
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Llamamos al método '.commit()' de 'conexion' para confirmar y guardar permanentemente los cambios en disco
    conexion.commit()
    # Llamamos al método '.close()' de 'conexion' para liberar el archivo SQLite y cerrar la conexión
    conexion.close()


def insertar_empleados_iniciales():
    """Inserta los 4 empleados base si la tabla employees está vacía."""

    conexion = conectar_bd()
    cursor = conexion.cursor()

    # Ejecutamos una consulta SQL que cuenta cuántas filas existen actualmente en la tabla 'employees'
    cursor.execute("SELECT COUNT(*) FROM employees")
    # Llamamos a '.fetchone()' para recuperar la primera fila resultante y accedemos al índice [0] (el conteo)
    total = cursor.fetchone()[0]
    if total == 0:
        # Llamamos a '.executemany()' del cursor para insertar todas las tuplas de EMPLEADOS_INICIALES de una vez
        # Los símbolos '?' son marcadores seguros que SQLite sustituye por cada elemento de la tupla
        cursor.executemany(
            """
            INSERT INTO employees (
                employee_code, full_name, department, role,
                can_use_model, can_manage_permissions, active
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            # Pasamos nuestra lista constante de 4 tuplas como segundo argumento
            EMPLEADOS_INICIALES,
        )
        # Guardamos permanentemente los 4 empleados insertados llamando a '.commit()'
        conexion.commit()
        print("Se han insertado los 4 empleados iniciales.")
    conexion.close()
