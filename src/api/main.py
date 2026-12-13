# ==============================================================================
# ARCHIVO: src/api/main.py
# FUNCIÓN: Servidor web y API REST principal del concesionario EV con FastAPI.
#          Sigue el estilo de los Talleres 4, 6 y 7: clases BaseModel de Pydantic,
#          funciones asíncronas (async def) y peticiones GET, POST, PUT, PATCH y DELETE.
# ==============================================================================

# Importamos el módulo estándar 'json' para convertir texto JSON a diccionarios (loads/load) y viceversa (dumps)
import json
# Importamos el módulo estándar 'os' para comprobar si existen carpetas o archivos en disco (os.path.exists)
import os
# Importamos 'Optional' del módulo estándar 'typing' para indicar parámetros que pueden valer un tipo o None (vacío)
from typing import Optional

# Importamos desde la librería 'fastapi':
# - FastAPI: clase principal para crear nuestra aplicación/servidor API
# - Header: función auxiliar que extrae valores de las cabeceras HTTP (como X-Employee-Code)
# - HTTPException: clase de excepción para devolver errores HTTP controlados (400, 401, 403, 404, 409)
from fastapi import FastAPI, Header, HTTPException
# Importamos la clase 'FileResponse' para enviar un archivo HTML completo (frontend/index.html) al navegador
from fastapi.responses import FileResponse
# Importamos la clase 'StaticFiles' para servir los archivos estáticos de la web (styles.css y app.js)
from fastapi.staticfiles import StaticFiles
# Importamos la clase 'BaseModel' de la librería 'pydantic' (como en el Taller 6) para definir y validar objetos JSON
from pydantic import BaseModel

# Importamos desde nuestro módulo 'src.db.database' las funciones de conexión, creación de tablas y empleados iniciales
from src.db.database import conectar_bd, crear_tablas, insertar_empleados_iniciales
# Importamos desde 'src.ml.predict' la función de inferencia y la función para recargar el modelo en memoria
from src.ml.predict import predecir_cliente, recargar_modelo
# Importamos desde 'src.ml.train' la ruta del JSON de métricas y la función de entrenamiento completo
from src.ml.train import RUTA_METRICAS, entrenar_y_guardar_modelo
# Importamos desde 'src.services.external_apis' las funciones que consultan las APIs externas con requests
from src.services.external_apis import (
    enriquecer_datos_financieros,
    obtener_precio_luz_kwh,
    obtener_tipo_cambio_usd_eur,
)
# Importamos desde 'src.services.subsidy' la función con la regla transparente de puntuación (0-5 puntos)
from src.services.subsidy import evaluar_subsidio

# Llamamos a 'crear_tablas()' nada más cargarse este archivo para asegurar que las 3 tablas existan en SQLite
crear_tablas()
# Llamamos a 'insertar_empleados_iniciales()' para sembrar los 4 roles base si la tabla employees estuviera vacía
insertar_empleados_iniciales()

# Instanciamos (creamos un objeto) de la clase 'FastAPI' y lo guardamos en la variable 'app'
# Este objeto 'app' es el que ejecuta uvicorn con: uv run uvicorn src.api.main:app --reload
app = FastAPI(title="API Concesionario EV - Big Data I")

# Comprobamos si existe la carpeta 'frontend' en el disco antes de montarla
if os.path.exists("frontend"):
    # Llamamos al método '.mount()' del objeto 'app' pasándole una instancia de la clase 'StaticFiles'
    # Así cualquier petición a '/static/styles.css' o '/static/app.js' devuelve el fichero dentro de 'frontend/'
    app.mount("/static", StaticFiles(directory="frontend"), name="static")


# ==============================================================================
# CLASES BASEMODEL DE PYDANTIC (COMO EN TALLER 6)
# Definimos moldes (clases que heredan de BaseModel) para que FastAPI valide
# automáticamente los datos JSON recibidos en las peticiones POST, PUT y PATCH.
# ==============================================================================

# Definimos la clase 'EmpleadoNuevo' heredando de 'BaseModel' para dar de alta empleados (POST /api/employees)
class EmpleadoNuevo(BaseModel):
    # Código único del empleado (cadena de texto obligatoria, ej. 'VEN-002')
    employee_code: str
    # Nombre completo del empleado (texto obligatorio)
    full_name: str
    # Departamento al que pertenece (texto obligatorio: Gerencia, Ventas, RRHH o Taller)
    department: str
    # Puesto o cargo del empleado (texto obligatorio)
    role: str
    # Permiso de uso del modelo predictivo (booleano True/False; por defecto False)
    can_use_model: bool = False
    # Permiso de gestión de permisos (booleano True/False; por defecto False)
    can_manage_permissions: bool = False
    # Si el empleado está activo en la empresa (booleano; por defecto True)
    active: bool = True


# Definimos la clase 'EmpleadoActualizar' heredando de 'BaseModel' para modificar empleados (PUT /api/employees/{code})
class EmpleadoActualizar(BaseModel):
    # Todos los campos son Optional[...] = None para permitir enviar solo los campos que queremos cambiar
    full_name: Optional[str] = None
    # Nuevo departamento (opcional)
    department: Optional[str] = None
    # Nuevo puesto (opcional)
    role: Optional[str] = None
    # Nuevo estado del permiso de uso del modelo (opcional)
    can_use_model: Optional[bool] = None
    # Nuevo estado del permiso de gestión de permisos (opcional)
    can_manage_permissions: Optional[bool] = None
    # Nuevo estado de activación del empleado (opcional)
    active: Optional[bool] = None


# Definimos la clase 'DatosCliente' heredando de 'BaseModel' para recibir el formulario de predicción (POST /api/predictions)
# Nota: incluye solo 12 variables porque 'Subsidy_Available' se elimina del formulario y se calcula automáticamente
class DatosCliente(BaseModel):
    # Edad del cliente en años (entero)
    Age: int
    # Ingresos anuales del cliente en dólares reales (decimal)
    Annual_Income_USD: float
    # Kilómetros de trayecto diario reales (decimal)
    Daily_Commute_km: float
    # Número de coches en propiedad (entero)
    Number_of_Cars_Owned: int
    # Estaciones de carga cerca del domicilio (entero)
    Charging_Stations_Near_Home: int
    # Estaciones de carga cerca del lugar de trabajo (entero)
    Charging_Stations_Near_Work: int
    # Nivel de conciencia ambiental en escala real de 1 a 5 (entero)
    Environmental_Concern_Level: int
    # Género del cliente (texto: Male, Female, Other)
    Gender: str
    # Tipo de entorno/ciudad (texto: Urban, Suburban, Rural)
    City_Type: str
    # Tipo de vehículo actual (texto: Sedan, SUV, Hatchback, Truck)
    Current_Car_Type: str
    # Posibilidad de instalar carga en casa (texto: Yes o No)
    Home_Charging_Possible: str
    # Nivel de ansiedad por autonomía (texto: Low, Medium, High)
    Range_Anxiety_Level: str


# Definimos la clase 'ConfirmarCompra' heredando de 'BaseModel' para confirmar la venta real (PATCH /confirm)
class ConfirmarCompra(BaseModel):
    # Resultado real confirmado por el comercial: 'Yes' o 'No'
    confirmed_will_buy: str


# ==============================================================================
# FUNCIONES AUXILIARES (CONVERSIÓN DE FILAS, PERMISOS RBAC Y CONSULTAS SQL)
# ==============================================================================

# Definimos la función 'fila_a_empleado' que transforma una fila de SQLite (sqlite3.Row) en un diccionario limpio
def fila_a_empleado(fila):
    # Docstring explicativo
    """Convierte una fila de SQLite en un diccionario fácil de devolver en JSON."""
    # Devolvemos un diccionario convirtiendo los enteros 0/1 de SQLite a booleanos True/False con 'bool()'
    return {
        "id": int(fila["id"]),
        "employee_code": fila["employee_code"],
        "full_name": fila["full_name"],
        "department": fila["department"],
        "role": fila["role"],
        "can_use_model": bool(fila["can_use_model"]),
        "can_manage_permissions": bool(fila["can_manage_permissions"]),
        "active": bool(fila["active"]),
        "created_at": fila["created_at"],
    }


# Definimos la función 'comprobar_permiso' que implementa el control de acceso por roles (RBAC)
# Recibe el código del empleado enviado en la cabecera HTTP y el tipo de permiso necesario ('modelo' o 'permisos')
def comprobar_permiso(codigo_empleado: Optional[str], permiso_necesario: str):
    # Docstring explicativo
    """Verifica que el empleado exista, esté activo y tenga el permiso requerido."""
    # Si la cabecera llegó vacía o no se envió, lanzamos (raise) una instancia de HTTPException con error 401 (No autorizado)
    if not codigo_empleado:
        raise HTTPException(
            status_code=401,
            detail="Falta la cabecera X-Employee-Code para identificar al empleado.",
        )

    # Limpiamos espacios sobrantes con '.strip()' y convertimos a mayúsculas con '.upper()' para comparar sin errores
    codigo = codigo_empleado.strip().upper()
    # Abrimos conexión a SQLite llamando a 'conectar_bd()'
    conexion = conectar_bd()
    # Creamos un cursor para ejecutar la consulta
    cursor = conexion.cursor()
    # Buscamos al empleado en la tabla 'employees' usando '?' como parámetro seguro
    cursor.execute(
        "SELECT * FROM employees WHERE UPPER(employee_code) = ?",
        (codigo,),
    )
    # Recuperamos la única fila coincidente (o None si no existe) con '.fetchone()'
    fila = cursor.fetchone()
    # Cerramos la conexión a la base de datos
    conexion.close()

    # Si 'fila' es None significa que el código de empleado no existe: devolvemos error 401
    if fila is None:
        raise HTTPException(status_code=401, detail=f"Empleado '{codigo}' no encontrado.")

    # Convertimos la fila SQLite en diccionario llamando a nuestra función auxiliar 'fila_a_empleado()'
    empleado = fila_a_empleado(fila)

    # Si el empleado está marcado como inactivo (active == False), bloqueamos el acceso con error 403 (Prohibido)
    if not empleado["active"]:
        raise HTTPException(status_code=403, detail=f"El empleado '{codigo}' está desactivado.")

    # Si la ruta requiere permiso de 'modelo' y el empleado no lo tiene (ej. Mecánico o RRHH), devolvemos error 403
    if permiso_necesario == "modelo" and not empleado["can_use_model"]:
        raise HTTPException(
            status_code=403,
            detail=f"Permiso denegado: {empleado['full_name']} ({empleado['role']}) no puede usar el modelo predictivo.",
        )

    # Si la ruta requiere permiso de 'permisos' y el empleado no lo tiene (ej. Ventas o Mecánico), devolvemos error 403
    if permiso_necesario == "permisos" and not empleado["can_manage_permissions"]:
        raise HTTPException(
            status_code=403,
            detail=f"Permiso denegado: {empleado['full_name']} ({empleado['role']}) no puede gestionar permisos.",
        )

    # Si superó todas las comprobaciones, devolvemos el diccionario con los datos del empleado autenticado
    return empleado


# Definimos la función 'calcular_conversion_por_columna' para agrupar clientes en SQLite y calcular el % de compra EV
def calcular_conversion_por_columna(conexion, columna, dividir_por_10=False):
    # Docstring explicativo
    """Calcula el % de clientes que compran EV agrupando por una columna."""
    # Operador ternario: si 'dividir_por_10' es True (como en Environmental_Concern_Level), dividimos por 10 en SQL
    expresion = f"CAST({columna} / 10 AS INTEGER)" if dividir_por_10 else columna
    # Construimos la consulta SQL de agregación: cuenta el total y suma 1 por cada fila donde Will_Buy_EV = 'Yes'
    consulta = f"""
        SELECT
            {expresion} AS category,
            COUNT(*) AS total,
            SUM(CASE WHEN Will_Buy_EV = 'Yes' THEN 1 ELSE 0 END) AS yes_count
        FROM clients
        WHERE Will_Buy_EV IN ('Yes', 'No')
        GROUP BY {expresion}
        ORDER BY category ASC
    """
    # Creamos un cursor sobre la conexión recibida por parámetro
    cursor = conexion.cursor()
    # Ejecutamos la consulta agrupada
    cursor.execute(consulta)
    # Recuperamos todas las filas agrupadas como una lista llamando a '.fetchall()'
    filas = cursor.fetchall()

    # Creamos una lista vacía 'resultado' para ir guardando cada categoría en formato diccionario
    resultado = []
    # Recorremos cada fila devuelta por SQLite con un bucle 'for'
    for fila in filas:
        # Convertimos el conteo total a entero
        total = int(fila["total"])
        # Convertimos el conteo de compradores ('Yes') a entero
        si = int(fila["yes_count"])
        # Calculamos el porcentaje evitando dividir entre cero si total fuera 0
        tasa = round((si / total) * 100, 2) if total > 0 else 0.0
        # Añadimos el diccionario de esta categoría a la lista 'resultado' con '.append()'
        resultado.append({
            "category": str(fila["category"]),
            "total": total,
            "yes_count": si,
            "yes_rate_pct": tasa,
        })
    # Devolvemos la lista completa lista para dibujar los gráficos en el navegador
    return resultado


# ==============================================================================
# RUTA RAÍZ: SIRVE LA INTERFAZ WEB HTML
# ==============================================================================

# Decorador '@app.get("/")': asocia una petición HTTP GET a la ruta raíz '/' con la función 'pagina_inicio'
@app.get("/")
# Definimos una función asíncrona ('async def', como en Taller 4) para atender peticiones concurrentes
async def pagina_inicio():
    # Instanciamos y devolvemos un objeto 'FileResponse' que entrega nuestro archivo 'frontend/index.html'
    return FileResponse("frontend/index.html")


# ==============================================================================
# PETICIONES GET MÍNIMAS Y DE ANALÍTICA (ESTADO, MÉTRICAS, APIs E INSIGHTS)
# ==============================================================================

# Decorador '@app.get("/api/health")': endpoint GET para comprobar que la API, la BD y las APIs externas responden bien
@app.get("/api/health")
async def estado_servidor():
    # Abrimos conexión a SQLite y creamos cursor
    conexion = conectar_bd()
    cursor = conexion.cursor()
    # Contamos cuántos clientes hay almacenados en la tabla 'clients'
    cursor.execute("SELECT COUNT(*) FROM clients")
    total_clientes = cursor.fetchone()[0]
    # Contamos cuántos empleados hay almacenados en la tabla 'employees'
    cursor.execute("SELECT COUNT(*) FROM employees")
    total_empleados = cursor.fetchone()[0]
    # Cerramos la conexión
    conexion.close()

    # Abrimos 'models/metrics.json' en modo lectura para conocer qué modelo está activo
    with open(RUTA_METRICAS, "r", encoding="utf-8") as f:
        metricas = json.load(f)

    # Devolvemos un diccionario que FastAPI convierte automáticamente en respuesta JSON
    return {
        "status": "ok",
        "total_clients": total_clientes,
        "total_employees": total_empleados,
        "active_model": metricas.get("best_model", "HistGradientBoosting"),
        "usd_eur": obtener_tipo_cambio_usd_eur(),
        "electricity_eur_kwh": obtener_precio_luz_kwh(),
    }


# Decorador '@app.get("/api/enrichment/rates")': devuelve en JSON el cambio USD->EUR y el precio actual de la luz
@app.get("/api/enrichment/rates")
async def tasas_externas():
    # Llama a las dos funciones de 'external_apis.py' y retorna sus resultados en un diccionario JSON
    return {
        "usd_eur": obtener_tipo_cambio_usd_eur(),
        "electricity_eur_kwh": obtener_precio_luz_kwh(),
    }


# Decorador '@app.get("/api/model/metrics")': devuelve la comparativa completa de los 3 modelos entrenados
@app.get("/api/model/metrics")
async def metricas_modelo():
    # Si todavía no existe el archivo JSON de métricas, lanzamos error HTTP 404 (No encontrado)
    if not os.path.exists(RUTA_METRICAS):
        raise HTTPException(status_code=404, detail="No existe models/metrics.json.")
    # Abrimos el JSON y devolvemos directamente el diccionario leído con 'json.load(f)'
    with open(RUTA_METRICAS, "r", encoding="utf-8") as f:
        return json.load(f)


# Decorador '@app.get("/api/insights/overview")': devuelve los KPIs globales y las tablas para los 4 gráficos de la Página 1
@app.get("/api/insights/overview")
async def resumen_insights():
    # Consultamos primero las dos APIs externas (con fallback automático si no hubiera red)
    cambio = obtener_tipo_cambio_usd_eur()
    luz = obtener_precio_luz_kwh()

    # Abrimos conexión a SQLite y creamos el cursor
    conexion = conectar_bd()
    cursor = conexion.cursor()
    # Ejecutamos una consulta SQL de agregación que calcula todos los KPIs en un solo barrido de la tabla 'clients'
    # Dividimos Annual_Income_USD y Daily_Commute_km entre 10.0 para devolver valores reales
    cursor.execute("""
        SELECT
            COUNT(*) AS total_clients,
            SUM(CASE WHEN Will_Buy_EV = 'Yes' THEN 1 ELSE 0 END) AS total_yes,
            AVG(Annual_Income_USD) / 10.0 AS avg_income_usd,
            AVG(Daily_Commute_km) / 10.0 AS avg_commute_km,
            SUM(CASE WHEN source = 'dealership' THEN 1 ELSE 0 END) AS dealership_leads
        FROM clients
    """)
    # Obtenemos la fila única con los 5 resultados agregados
    kpi = cursor.fetchone()

    # Extraemos y convertimos cada valor a int/float (usando 'or 0' por seguridad si la tabla estuviera vacía)
    total_clientes = int(kpi["total_clients"] or 0)
    total_si = int(kpi["total_yes"] or 0)
    media_usd = round(float(kpi["avg_income_usd"] or 0), 2)
    media_km = round(float(kpi["avg_commute_km"] or 0), 2)
    leads_concesionario = int(kpi["dealership_leads"] or 0)

    # Calculamos la tasa global de conversión a vehículo eléctrico (%)
    tasa_conversion = round((total_si / total_clientes) * 100, 2) if total_clientes > 0 else 0.0

    # Llamamos a nuestra función auxiliar 'calcular_conversion_por_columna' para cada variable del dashboard
    desgloses = {
        "environmental_concern": calcular_conversion_por_columna(
            conexion, "Environmental_Concern_Level", dividir_por_10=True
        ),
        "subsidy_available": calcular_conversion_por_columna(conexion, "Subsidy_Available"),
        "city_type": calcular_conversion_por_columna(conexion, "City_Type"),
        "range_anxiety": calcular_conversion_por_columna(conexion, "Range_Anxiety_Level"),
        "home_charging": calcular_conversion_por_columna(conexion, "Home_Charging_Possible"),
        "current_car_type": calcular_conversion_por_columna(conexion, "Current_Car_Type"),
    }
    # Cerramos la conexión a SQLite
    conexion.close()

    # Devolvemos la respuesta estructurada con 3 bloques: kpis, rates (APIs externas) y breakdowns (gráficos)
    return {
        "kpis": {
            "total_clients": total_clientes,
            "total_yes": total_si,
            "conversion_rate_pct": tasa_conversion,
            "avg_income_usd": media_usd,
            # Convertimos la renta media en dólares a euros multiplicando por el tipo de cambio en vivo
            "avg_income_eur": round(media_usd * cambio["rate"], 2),
            "avg_commute_km": media_km,
            "dealership_leads": leads_concesionario,
        },
        "rates": {
            "usd_eur": cambio,
            "electricity_eur_kwh": luz,
        },
        "breakdowns": desgloses,
    }


# Decorador '@app.get("/api/insights/clients")': petición GET con parámetros por query (?city_type=Rural&limit=5, como Taller 4)
@app.get("/api/insights/clients")
async def consultar_clientes(
    # Parámetros opcionales por query: si el usuario no los envía en la URL, valen None
    city_type: Optional[str] = None,
    current_car_type: Optional[str] = None,
    subsidy_available: Optional[str] = None,
    will_buy_ev: Optional[str] = None,
    # Paginación: por defecto devuelve 20 filas empezando en el desplazamiento 0
    limit: int = 20,
    offset: int = 0,
):
    # Lista donde iremos acumulando las cláusulas SQL del filtro (ej. "City_Type = ?")
    condiciones = []
    # Lista donde guardaremos los valores correspondientes a cada '?' de forma segura
    parametros = []

    # Por cada filtro recibido, añadimos la condición SQL y su valor a las listas
    if city_type:
        condiciones.append("City_Type = ?")
        parametros.append(city_type)
    if current_car_type:
        condiciones.append("Current_Car_Type = ?")
        parametros.append(current_car_type)
    if subsidy_available:
        condiciones.append("Subsidy_Available = ?")
        parametros.append(subsidy_available)
    if will_buy_ev:
        condiciones.append("Will_Buy_EV = ?")
        parametros.append(will_buy_ev)

    # Si hay al menos una condición, construimos "WHERE cond1 AND cond2 ..."; si no, cadena vacía
    where_sql = ""
    if len(condiciones) > 0:
        where_sql = "WHERE " + " AND ".join(condiciones)

    # Añadimos al final los parámetros de LIMIT y OFFSET
    parametros.append(limit)
    parametros.append(offset)

    # Abrimos conexión a SQLite y ejecutamos la consulta devolviendo las 3 columnas ×10 ya divididas por 10
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute(
        f"""
        SELECT
            id, Age,
            ROUND(Annual_Income_USD / 10.0, 2) AS Annual_Income_USD,
            ROUND(Daily_Commute_km / 10.0, 2) AS Daily_Commute_km,
            Number_of_Cars_Owned, Charging_Stations_Near_Home, Charging_Stations_Near_Work,
            CAST(Environmental_Concern_Level / 10 AS INTEGER) AS Environmental_Concern_Level,
            Gender, City_Type, Current_Car_Type, Home_Charging_Possible,
            Subsidy_Available, Range_Anxiety_Level, Will_Buy_EV, source
        FROM clients
        {where_sql}
        ORDER BY id DESC
        LIMIT ? OFFSET ?
        """,
        parametros,
    )
    # Recuperamos las filas encontradas y cerramos la conexión
    filas = cursor.fetchall()
    conexion.close()

    # Convertimos cada sqlite3.Row a diccionario estándar de Python con una comprensión de lista
    lista = [dict(f) for f in filas]
    # Devolvemos los metadatos de paginación y la lista de clientes
    return {"limit": limit, "offset": offset, "count": len(lista), "items": lista}


# ==============================================================================
# CRUD DE EMPLEADOS Y PERMISOS (RBAC): GET, POST, PUT Y DELETE
# ==============================================================================

# Operación READ (R del CRUD): lista todos los empleados del concesionario
@app.get("/api/employees")
async def listar_empleados():
    # Abrimos conexión, consultamos todos los registros ordenados por departamento y código, y cerramos
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM employees ORDER BY department ASC, employee_code ASC")
    filas = cursor.fetchall()
    conexion.close()

    # Convertimos cada fila mediante 'fila_a_empleado()' y devolvemos el diccionario JSON
    empleados = [fila_a_empleado(f) for f in filas]
    return {"items": empleados}


# Operación READ por parámetro de ruta (path parameter, como en Taller 4 y Taller 6): obtiene un empleado por código
@app.get("/api/employees/{employee_code}")
async def obtener_empleado(employee_code: str):
    # Abrimos conexión y buscamos el código en mayúsculas sin espacios
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute(
        "SELECT * FROM employees WHERE UPPER(employee_code) = ?",
        (employee_code.strip().upper(),),
    )
    fila = cursor.fetchone()
    conexion.close()

    # Si no existe ningún empleado con ese código, lanzamos error HTTP 404
    if fila is None:
        raise HTTPException(status_code=404, detail="Empleado no encontrado.")
    # Si existe, devolvemos su diccionario
    return fila_a_empleado(fila)


# Operación CREATE (C del CRUD): crea un nuevo empleado mediante petición POST (código 201 = Creado)
@app.post("/api/employees", status_code=201)
async def crear_empleado(
    # FastAPI valida automáticamente el cuerpo JSON contra nuestra clase BaseModel 'EmpleadoNuevo'
    nuevo: EmpleadoNuevo,
    # Extraemos la cabecera HTTP 'X-Employee-Code' para saber qué usuario está intentando crear al empleado
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Llamamos a nuestra función RBAC: solo Gerencia o RRHH (can_manage_permissions=1) pueden continuar
    comprobar_permiso(x_employee_code, "permisos")

    # Normalizamos el código del nuevo empleado en mayúsculas
    codigo = nuevo.employee_code.strip().upper()
    conexion = conectar_bd()
    cursor = conexion.cursor()

    # Comprobamos si ya existe otro empleado con el mismo código para evitar duplicados
    cursor.execute("SELECT 1 FROM employees WHERE UPPER(employee_code) = ?", (codigo,))
    if cursor.fetchone() is not None:
        conexion.close()
        # Error HTTP 409 (Conflicto) si el código ya está registrado
        raise HTTPException(status_code=409, detail=f"Ya existe un empleado con código '{codigo}'.")

    # Insertamos la nueva fila en SQLite convirtiendo los booleanos a 0/1 con 'int()'
    cursor.execute(
        """
        INSERT INTO employees (
            employee_code, full_name, department, role,
            can_use_model, can_manage_permissions, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            codigo,
            nuevo.full_name.strip(),
            nuevo.department.strip(),
            nuevo.role.strip(),
            int(nuevo.can_use_model),
            int(nuevo.can_manage_permissions),
            int(nuevo.active),
        ),
    )
    # Guardamos permanentemente en el fichero .db
    conexion.commit()

    # Leemos la fila recién insertada (para incluir su 'id' y 'created_at' generados por SQLite)
    cursor.execute("SELECT * FROM employees WHERE employee_code = ?", (codigo,))
    fila = cursor.fetchone()
    conexion.close()
    # Devolvemos el empleado creado en JSON
    return fila_a_empleado(fila)


# Operación UPDATE (U del CRUD): actualiza los datos o permisos de un empleado existente mediante PUT
@app.put("/api/employees/{employee_code}")
async def actualizar_empleado(
    # Código del empleado pasado en la URL (path parameter)
    employee_code: str,
    # Cuerpo JSON validado con nuestra clase BaseModel 'EmpleadoActualizar'
    cambios: EmpleadoActualizar,
    # Cabecera con el código del usuario que realiza la acción
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Verificamos permiso de gestión de permisos (Gerencia o RRHH)
    comprobar_permiso(x_employee_code, "permisos")

    # Normalizamos el código y buscamos el registro actual en SQLite
    codigo = employee_code.strip().upper()
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM employees WHERE UPPER(employee_code) = ?", (codigo,))
    fila = cursor.fetchone()

    # Si el empleado no existe, cerramos y devolvemos error HTTP 404
    if fila is None:
        conexion.close()
        raise HTTPException(status_code=404, detail="Empleado no encontrado.")

    # Convertimos la fila actual en diccionario para poder conservar los campos que no se envíen
    actual = fila_a_empleado(fila)

    # Por cada campo: si llegó un valor nuevo (not None), usamos el nuevo; si no, mantenemos el que ya tenía en BD
    nombre = cambios.full_name if cambios.full_name is not None else actual["full_name"]
    depto = cambios.department if cambios.department is not None else actual["department"]
    puesto = cambios.role if cambios.role is not None else actual["role"]
    usa_modelo = cambios.can_use_model if cambios.can_use_model is not None else actual["can_use_model"]
    gestiona = cambios.can_manage_permissions if cambios.can_manage_permissions is not None else actual["can_manage_permissions"]
    activo = cambios.active if cambios.active is not None else actual["active"]

    # Ejecutamos la sentencia SQL UPDATE para guardar los nuevos valores en disco
    cursor.execute(
        """
        UPDATE employees
        SET full_name = ?, department = ?, role = ?,
            can_use_model = ?, can_manage_permissions = ?, active = ?
        WHERE UPPER(employee_code) = ?
        """,
        (nombre, depto, puesto, int(usa_modelo), int(gestiona), int(activo), codigo),
    )
    conexion.commit()

    # Recuperamos la fila actualizada para devolverla como confirmación en la respuesta JSON
    cursor.execute("SELECT * FROM employees WHERE UPPER(employee_code) = ?", (codigo,))
    actualizado = cursor.fetchone()
    conexion.close()
    return fila_a_empleado(actualizado)


# Operación DELETE (D del CRUD): elimina un empleado de la tabla 'employees'
@app.delete("/api/employees/{employee_code}")
async def borrar_empleado(
    employee_code: str,
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Comprobamos permiso y guardamos en 'admin' el diccionario del usuario que ordena el borrado
    admin = comprobar_permiso(x_employee_code, "permisos")
    codigo = employee_code.strip().upper()

    # Regla de seguridad: impedimos que el administrador borre su propio usuario activo (error HTTP 400)
    if codigo == admin["employee_code"].upper():
        raise HTTPException(status_code=400, detail="No puedes borrar tu propio usuario activo.")

    # Abrimos conexión y ejecutamos DELETE
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM employees WHERE UPPER(employee_code) = ?", (codigo,))
    # El atributo '.rowcount' del cursor indica cuántas filas fueron borradas realmente (0 o 1)
    borrados = cursor.rowcount
    conexion.commit()
    conexion.close()

    # Si no borró ninguna fila es que el código no existía (error HTTP 404)
    if borrados == 0:
        raise HTTPException(status_code=404, detail="Empleado no encontrado.")
    # Devolvemos confirmación JSON
    return {"deleted": True, "employee_code": codigo}


# ==============================================================================
# CRUD DE PREDICCIONES, CONFIRMACIÓN DE COMPRA REAL Y REENTRENAMIENTO
# ==============================================================================

# Operación READ: consulta el historial de predicciones guardadas en 'predictions_log'
@app.get("/api/predictions")
async def listar_predicciones(
    # Límite máximo de filas a devolver (por defecto 50)
    limit: int = 50,
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Solo empleados con permiso de 'modelo' (Gerente o Ventas) pueden consultar el historial
    comprobar_permiso(x_employee_code, "modelo")

    # Consultamos las últimas 'limit' predicciones ordenadas por id descendente (más nuevas primero)
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute(
        "SELECT * FROM predictions_log ORDER BY id DESC LIMIT ?",
        (limit,),
    )
    filas = cursor.fetchall()
    conexion.close()

    # Recorremos las filas convirtiendo el texto 'features_json' de vuelta a diccionario Python con 'json.loads()'
    lista = []
    for fila in filas:
        item = dict(fila)
        # '.pop()' extrae y elimina la clave 'features_json' del diccionario
        texto_json = item.pop("features_json", None)
        item["features"] = json.loads(texto_json) if texto_json else None
        lista.append(item)
    return {"items": lista}


# Operación CREATE (POST): flujo principal de enriquecimiento + subsidio + predicción IA + guardado en SQLite
@app.post("/api/predictions", status_code=201)
async def crear_prediccion(
    # Cuerpo JSON validado contra nuestra clase BaseModel 'DatosCliente' (12 campos, sin Subsidy_Available)
    cliente: DatosCliente,
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Comprobamos permiso RBAC: solo Gerencia o Ventas pueden usar el modelo predictivo
    empleado = comprobar_permiso(x_employee_code, "modelo")

    # Paso 1: llamamos al servicio de APIs externas para convertir renta USD->EUR y calcular ahorro EV vs gasolina
    financieros = enriquecer_datos_financieros(
        cliente.Annual_Income_USD, cliente.Daily_Commute_km
    )

    # Paso 2: calculamos automáticamente 'Subsidy_Available' con nuestra regla transparente de 0 a 5 puntos
    subsidio = evaluar_subsidio(
        financieros["annual_income_eur"],
        cliente.Daily_Commute_km,
        cliente.Number_of_Cars_Owned,
        cliente.City_Type,
        cliente.Home_Charging_Possible,
    )

    # Paso 3: convertimos el objeto BaseModel 'cliente' a diccionario Python llamando a su método '.model_dump()'
    datos_modelo = cliente.model_dump()
    # Añadimos la 13.ª variable ('Subsidy_Available') recién calculada por la regla de negocio
    datos_modelo["Subsidy_Available"] = subsidio["subsidy_available"]
    # Llamamos a nuestra función de inferencia 'predecir_cliente()' que usa OneHotEncoder + HistGradientBoosting
    prediccion = predecir_cliente(datos_modelo)

    # Paso 4: persistimos el resultado completo en la tabla 'predictions_log' de SQLite
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute(
        """
        INSERT INTO predictions_log (
            client_id, employee_code, predicted_will_buy, probability_yes,
            calculated_subsidy, exchange_rate_usd_eur, electricity_price_eur_kwh,
            estimated_annual_savings_eur, confirmed_will_buy, features_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
        """,
        (
            None,
            empleado["employee_code"],
            prediccion["predicted_will_buy"],
            prediccion["probability_yes"],
            subsidio["subsidy_available"],
            financieros["exchange_rate_usd_eur"],
            financieros["electricity_price_eur_kwh"],
            financieros["estimated_annual_savings_eur"],
            # Serializamos el diccionario de 13 variables a texto JSON con 'json.dumps()' para guardarlo en SQLite
            json.dumps(datos_modelo, ensure_ascii=False),
        ),
    )
    # Recuperamos el id autoincremental generado por SQLite mediante el atributo '.lastrowid' del cursor
    id_prediccion = cursor.lastrowid
    conexion.commit()
    conexion.close()

    # Devolvemos la respuesta completa que la web pinta en la tarjeta de resultados
    return {
        "prediction_id": id_prediccion,
        "employee": {
            "employee_code": empleado["employee_code"],
            "full_name": empleado["full_name"],
            "role": empleado["role"],
        },
        "financials": financieros,
        "subsidy": subsidio,
        "prediction": prediccion,
    }


# Operación UPDATE parcial (PATCH): el comercial confirma si el cliente compró de verdad el EV
# Solo los clientes con resultado real confirmado se insertan en la tabla 'clients' para futuros reentrenamientos
@app.patch("/api/predictions/{prediction_id}/confirm")
async def confirmar_resultado_real(
    prediction_id: int,
    datos: ConfirmarCompra,
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Verificamos permiso de uso del modelo
    comprobar_permiso(x_employee_code, "modelo")

    # Validamos que el valor enviado sea exactamente 'Yes' o 'No'
    if datos.confirmed_will_buy not in ("Yes", "No"):
        raise HTTPException(status_code=400, detail="El valor debe ser 'Yes' o 'No'.")

    # Buscamos la predicción por su id en 'predictions_log'
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM predictions_log WHERE id = ?", (prediction_id,))
    registro = cursor.fetchone()

    # Si no existe, cerramos conexión y devolvemos 404
    if registro is None:
        conexion.close()
        raise HTTPException(status_code=404, detail="Predicción no encontrada.")

    # Comprobamos si esta predicción ya tenía un cliente asociado en la tabla 'clients'
    client_id = registro["client_id"]

    # Si todavía no estaba en 'clients', la insertamos ahora con su etiqueta real confirmada
    if client_id is None:
        # Recuperamos las 13 características desde el texto JSON guardado en 'features_json'
        caracteristicas = json.loads(registro["features_json"])
        # Calculamos el siguiente id disponible en la tabla 'clients' (máximo actual + 1, como en Taller 6)
        cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM clients")
        nuevo_id = cursor.fetchone()[0]

        # Insertamos el cliente confirmado en 'clients' con source = 'dealership'
        # Multiplicamos las 3 columnas escaladas por 10 para mantener exactamente el mismo formato que los 668.665 datos originales
        cursor.execute(
            """
            INSERT INTO clients (
                id, Age, Annual_Income_USD, Daily_Commute_km, Number_of_Cars_Owned,
                Charging_Stations_Near_Home, Charging_Stations_Near_Work,
                Environmental_Concern_Level, Gender, City_Type, Current_Car_Type,
                Home_Charging_Possible, Subsidy_Available, Range_Anxiety_Level,
                Will_Buy_EV, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'dealership')
            """,
            (
                nuevo_id,
                int(caracteristicas["Age"]),
                float(caracteristicas["Annual_Income_USD"]) * 10,
                float(caracteristicas["Daily_Commute_km"]) * 10,
                int(caracteristicas["Number_of_Cars_Owned"]),
                int(caracteristicas["Charging_Stations_Near_Home"]),
                int(caracteristicas["Charging_Stations_Near_Work"]),
                int(caracteristicas["Environmental_Concern_Level"]) * 10,
                caracteristicas["Gender"],
                caracteristicas["City_Type"],
                caracteristicas["Current_Car_Type"],
                caracteristicas["Home_Charging_Possible"],
                caracteristicas["Subsidy_Available"],
                caracteristicas["Range_Anxiety_Level"],
                datos.confirmed_will_buy,
            ),
        )
        # Guardamos el nuevo id generado
        client_id = nuevo_id
    # Si ya se había confirmado anteriormente y el comercial cambia de opinión (ej. de No a Yes), actualizamos 'clients'
    else:
        cursor.execute(
            "UPDATE clients SET Will_Buy_EV = ? WHERE id = ?",
            (datos.confirmed_will_buy, client_id),
        )

    # Actualizamos la fila de 'predictions_log' vinculándola al 'client_id' y guardando su confirmación
    cursor.execute(
        "UPDATE predictions_log SET client_id = ?, confirmed_will_buy = ? WHERE id = ?",
        (client_id, datos.confirmed_will_buy, prediction_id),
    )
    # Confirmamos y cerramos la conexión
    conexion.commit()
    conexion.close()

    return {
        "prediction_id": prediction_id,
        "client_id": client_id,
        "confirmed_will_buy": datos.confirmed_will_buy,
        "persisted_to_clients": True,
    }


# Operación DELETE: borra una predicción del historial (y su lead en 'clients' si fue creada desde el concesionario)
@app.delete("/api/predictions/{prediction_id}")
async def borrar_prediccion(
    prediction_id: int,
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Verificamos permiso de uso del modelo
    comprobar_permiso(x_employee_code, "modelo")

    # Buscamos si existe la predicción y si tiene un 'client_id' vinculado
    conexion = conectar_bd()
    cursor = conexion.cursor()
    cursor.execute("SELECT client_id FROM predictions_log WHERE id = ?", (prediction_id,))
    fila = cursor.fetchone()

    if fila is None:
        conexion.close()
        raise HTTPException(status_code=404, detail="Predicción no encontrada.")

    # Si estaba vinculada a un lead confirmado del concesionario, lo borramos también (nunca borra filas 'original')
    if fila["client_id"] is not None:
        cursor.execute(
            "DELETE FROM clients WHERE id = ? AND source = 'dealership'",
            (fila["client_id"],),
        )

    # Borramos la entrada del historial 'predictions_log'
    cursor.execute("DELETE FROM predictions_log WHERE id = ?", (prediction_id,))
    conexion.commit()
    conexion.close()
    return {"deleted": True, "prediction_id": prediction_id}


# Endpoint POST para reentrenar el modelo bajo demanda con todos los datos (originales + leads confirmados)
@app.post("/api/model/retrain")
async def reentrenar_modelo(
    x_employee_code: Optional[str] = Header(default=None, alias="X-Employee-Code"),
):
    # Verificamos permiso de uso del modelo
    comprobar_permiso(x_employee_code, "modelo")
    # Llamamos a 'entrenar_y_guardar_modelo()' (entrena los 3 modelos, guarda el mejor en disco y actualiza metrics.json)
    resumen = entrenar_y_guardar_modelo()
    # Llamamos a 'recargar_modelo()' para que las próximas predicciones usen al instante el nuevo archivo .pkl en memoria
    recargar_modelo()
    # Devolvemos las nuevas métricas en JSON
    return resumen
