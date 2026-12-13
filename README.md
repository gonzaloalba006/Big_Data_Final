# Proyecto Final — Big Data I (ESIC University)

**Sistema Predictivo de Propensión de Compra de Vehículos Eléctricos (EV) para un Concesionario**

Desarrollado siguiendo el framework **CRISP-DM** (*Cross-Industry Standard Process for Data Mining*) con **Python 3.12**, **FastAPI**, **SQLite**, enriquecimiento en tiempo real mediante **APIs externas** (`requests`), regla de negocio transparente para subvenciones, control de acceso basado en roles (**RBAC**) e interfaz web en **HTML/CSS/JS**.

---

## Repositorio GitHub

- **URL del repositorio para clonar el proyecto:** https://github.com/gonzaloalba006/Big_Data_Final.git

---

## 1. Visión de Negocio y Marco CRISP-DM

1. **Comprensión del negocio:** Un concesionario de automóviles quiere anticipar qué clientes tienen mayor probabilidad de comprar un vehículo eléctrico (`Will_Buy_EV = Yes/No`) para priorizar esfuerzos comerciales, calcular de forma transparente si el cliente puede acceder a una subvención y mostrarle el ahorro económico anual real frente a un coche de gasolina.
2. **Comprensión de los datos (`src/ml/eda.py`):** Dataset de **668.665 registros** y **15 columnas** (7 numéricas, 6 categóricas, `id` y objetivo `Will_Buy_EV`), sin valores nulos ni duplicados.
   - **Hallazgo clave del EDA:** Tres variables numéricas vienen multiplicadas por 10 en el fichero original (`Annual_Income_USD`, `Daily_Commute_km` y `Environmental_Concern_Level`).
   - **Desbalanceo de clases:** El **82,54%** de los clientes no compran EV (`No`) frente al **17,46%** que sí compran (`Yes`).
   - **Variables más influyentes:** Conciencia ambiental (`+0,4641`), disponibilidad de subsidio (`27,47%` de compra con subsidio frente a `0,58%` sin subsidio) e ingresos anuales (`+0,2257`).
3. **Preparación de los datos (`src/db/ingest.py` y `src/ml/train.py`):** Volcado del Excel a **SQLite** con índices, corrección de las escalas ×10 (`÷ 10`) y codificación de variables categóricas con `OneHotEncoder`.
4. **Modelado y Evaluación (`src/ml/train.py`):** División estratificada **80% entrenamiento / 20% test** (534.932 / 133.733 registros) y comparación de 3 clasificadores con `class_weight="balanced"`:
   - `LogisticRegression`: ROC-AUC `0,9349`
   - `RandomForestClassifier`: ROC-AUC `0,9380`
   - **`HistGradientBoostingClassifier` (ganador):** Accuracy `0,8523` · Recall `0,9127` · F1 `0,6833` · **ROC-AUC `0,9409`**
5. **Despliegue (`src/api/main.py` + `frontend/`):** API REST con FastAPI (peticiones `GET` mínimas + CRUD completo `POST`/`PUT`/`PATCH`/`DELETE`), persistencia en SQLite, enriquecimiento con APIs externas, RBAC y aplicación web de 3 páginas.

---

## 2. Estructura Completa de Carpetas y Función de Cada Fichero

```text
Final_Big_Data/
├── .vscode/
│   └── settings.json                # Configura el intérprete Python de .venv en VS Code
├── data/
│   ├── raw/
│   │   └── Proyecto_Final.xlsx      # Dataset original (668.665 filas, 45,83 MB, solo lectura)
│   └── processed/
│       ├── ev_dealership.db         # Base de datos SQLite (tablas clients, employees, predictions_log)
│       └── eda_report.md            # Informe generado automáticamente por src/ml/eda.py
├── models/
│   ├── onehotencoder.pkl            # Codificador OneHotEncoder entrenado (como en Taller 7)
│   ├── modelo_ev.pkl                # Modelo ganador HistGradientBoosting guardado con joblib
│   └── metrics.json                 # Métricas de validación y comparativa de los 3 modelos
├── src/
│   ├── db/
│   │   ├── database.py              # Conexión SQLite, esquema de 3 tablas y 4 empleados iniciales
│   │   └── ingest.py                # Carga Proyecto_Final.xlsx en SQLite y crea índices
│   ├── services/
│   │   ├── external_apis.py         # Consumo de APIs externas con requests (USD->EUR y precio luz)
│   │   └── subsidy.py               # Regla de negocio por puntuación transparente (0 a 5 puntos)
│   ├── ml/
│   │   ├── eda.py                   # Análisis exploratorio (nulos, describe, value_counts, corr)
│   │   ├── train.py                 # Limpieza, OneHotEncoder, split 80/20, entrenamiento y guardado
│   │   └── predict.py               # Carga los .pkl con joblib y predice para un cliente nuevo
│   └── api/
│       └── main.py                  # Servidor FastAPI, clases BaseModel, RBAC y todos los endpoints
├── frontend/
│   ├── index.html                   # Interfaz web de 3 páginas (Insights, Predicción y Permisos)
│   ├── styles.css                   # Estilos visuales, rejillas adaptables y badges RBAC
│   └── app.js                       # Lógica JavaScript: gráficos Chart.js y llamadas fetch a la API
├── presentación/                    # Carpeta para el PowerPoint de la defensa en clase
├── .gitignore                       # Archivos excluidos del repositorio Git (.venv, __pycache__, etc.)
├── .python-version                  # Versión exacta de Python fijada para el entorno (3.12)
├── pyproject.toml                   # Metadatos del proyecto y librerías gestionadas con uv
├── uv.lock                          # Versiones exactas bloqueadas de todas las dependencias
└── README.md                        # Esta documentación completa del proyecto
```

### Detalle carpeta por carpeta y archivo por archivo

#### Carpeta `.vscode/`
- **`.vscode/settings.json`**: Indica a Visual Studio Code dónde está el ejecutable `python.exe` del entorno virtual `.venv` creado por `uv` para que no haya errores de `ModuleNotFoundError` (como los vistos en el Taller 4).

#### Carpeta `data/`
- **`data/raw/Proyecto_Final.xlsx`**: Archivo Excel original proporcionado para el proyecto. Se conserva sin modificar como fuente histórica de partida.
- **`data/processed/ev_dealership.db`**: Base de datos **SQLite** en un único fichero local (~85 MB). Almacena tres tablas:
  - `clients`: los 668.665 clientes originales (`source = 'original'`) más los nuevos leads reales confirmados en el concesionario (`source = 'dealership'`).
  - `employees`: plantilla del concesionario con sus dos permisos RBAC (`can_use_model` y `can_manage_permissions`).
  - `predictions_log`: historial de todas las predicciones hechas por el equipo de ventas, incluyendo sus datos de entrada en JSON (`features_json`), ahorro estimado y confirmación posterior.
- **`data/processed/eda_report.md`**: Informe en texto generado por `src/ml/eda.py` con conteo de nulos, estadísticas descriptivas y correlaciones.

#### Carpeta `models/`
- **`models/onehotencoder.pkl`**: Objeto `OneHotEncoder` ya ajustado con todas las categorías del dataset, guardado con `joblib.dump()` (exactamente igual que en el **Taller 7**). Permite transformar a `0/1` los datos de texto de cualquier cliente nuevo exactamente en el mismo orden de columnas que se usó al entrenar.
- **`models/modelo_ev.pkl`**: Modelo clasificador ganador (`HistGradientBoostingClassifier`) guardado y comprimido con `joblib.dump(..., compress=3)` (solo 0,17 MB).
- **`models/metrics.json`**: Archivo JSON con la fecha de entrenamiento, número de filas de train/test, modelo ganador y las métricas (`accuracy`, `precision`, `recall`, `f1`, `roc_auc`, `confusion_matrix` y tiempo) de los 3 modelos comparados. La API sirve este archivo en `GET /api/model/metrics` para dibujarlo en la web.

#### Carpeta `src/db/` (Capa de Datos)
- **`src/db/database.py`**:
  - Define las constantes `RUTA_EXCEL`, `RUTA_BD` y la lista `EMPLEADOS_INICIALES` (4 roles base: Gerente, Comercial, RRHH y Mecánico).
  - `conectar_bd()`: abre la conexión SQLite configurando `row_factory = sqlite3.Row` para leer cada columna por su nombre.
  - `crear_tablas()`: ejecuta las sentencias `CREATE TABLE IF NOT EXISTS` para `clients`, `employees` y `predictions_log`.
  - `insertar_empleados_iniciales()`: comprueba si `employees` está vacía (`SELECT COUNT(*)`) e inserta los 4 empleados base solo la primera vez.
- **`src/db/ingest.py`**:
  - `cargar_excel_a_sqlite()`: lee `Proyecto_Final.xlsx` con `pd.read_excel()`, añade `source = "original"`, vuelca el DataFrame en SQLite en bloques de 20.000 filas mediante `df.to_sql()` y crea 4 índices SQLite (`Will_Buy_EV`, `City_Type`, `Current_Car_Type`, `Subsidy_Available`) para que las consultas de la API sean instantáneas.

#### Carpeta `src/services/` (Lógica de Negocio y APIs Externas)
- **`src/services/external_apis.py`**:
  - Usa la librería `requests` (exactamente igual que en los **Talleres 1 y 2**) con `timeout=5` y bloques `try / except` de respaldo (*fallback*) para que la aplicación **nunca falle** aunque se pierda internet durante la defensa.
  - `obtener_tipo_cambio_usd_eur()`: consulta **Frankfurter API** (`https://api.frankfurter.dev/v1/latest?from=USD&to=EUR`) para convertir dólares a euros (respaldo: `0,92`).
  - `obtener_precio_luz_kwh()`: consulta el JSON público de **preciotarifaluz.es (Red Eléctrica)** para obtener el precio medio diario del kWh en España (respaldo: `0,15 €/kWh`).
  - `enriquecer_datos_financieros(ingresos_usd, km_diarios)`: convierte la renta anual a EUR y compara el coste diario y anual (300 días/año) de conducir un EV (`0,17 kWh/km`) frente a un coche de gasolina (`0,068 L/km` a `1,60 €/L`), calculando el ahorro anual estimado en euros.
- **`src/services/subsidy.py`**:
  - `evaluar_subsidio(...)`: sustituye la entrada manual de `Subsidy_Available` en el formulario por un sistema transparente de **0 a 5 puntos** (elegible si obtiene **≥ 3 puntos**):
    1. Renta anual en EUR: `<= 75.000 €` (**+2 pts**), `75.001–95.000 €` (**+1 pt**), `> 95.000 €` (**0 pts**).
    2. Recorrido diario: `<= 50 km/día` (**+1 pt**).
    3. Vehículo único en el hogar: `Number_of_Cars_Owned == 1` (**+1 pt**).
    4. Entorno rural o recarga doméstica: `City_Type == "Rural"` o `Home_Charging_Possible == "Yes"` (**+1 pt**).

#### Carpeta `src/ml/` (Machine Learning / CRISP-DM)
- **`src/ml/eda.py`**: Carga la tabla `clients` en un DataFrame de pandas y calcula nulos (`isnull().sum()`), estadísticas (`describe()`), porcentaje de múltiplos de 10 (`% 10 == 0`), balance objetivo (`value_counts()`), tasa de compra por subsidio (`groupby`) y matriz de correlaciones (`corr()`), guardando el resultado en `data/processed/eda_report.md`.
- **`src/ml/train.py`**: Implementa todo el pipeline de entrenamiento siguiendo el **Taller 7**: lee clientes confirmados desde SQLite, divide entre 10 las 3 columnas escaladas, ajusta y aplica `OneHotEncoder`, concatena numéricas + codificadas con `pd.concat`, divide 80/20 estratificado con `train_test_split`, entrena y evalúa 3 clasificadores (`LogisticRegression`, `HistGradientBoostingClassifier` y `RandomForestClassifier`), elige el ganador por `ROC-AUC`, y guarda `onehotencoder.pkl`, `modelo_ev.pkl` y `metrics.json`.
- **`src/ml/predict.py`**: Mantiene el codificador y el modelo cargados en memoria RAM (`recargar_modelo()` usando `joblib.load()`). La función `predecir_cliente(datos_cliente)` crea un `DataFrame` de 1 fila, aplica `codificador.transform()` (nunca `fit_transform`), concatena con las numéricas y llama a `modelo.predict_proba()` para devolver `"Yes"`/`"No"` y las probabilidades exactas.

#### Carpeta `src/api/` (Servidor FastAPI y Control RBAC)
- **`src/api/main.py`**:
  - Inicializa las tablas y empleados al arrancar, instancia `app = FastAPI(...)` y monta la carpeta `frontend/` en `/static`.
  - Define 4 clases `BaseModel` de Pydantic (`EmpleadoNuevo`, `EmpleadoActualizar`, `DatosCliente`, `ConfirmarCompra`) como en el **Taller 6** para validar automáticamente los JSON entrantes.
  - Implementa `comprobar_permiso(codigo_empleado, permiso_necesario)` leyendo la cabecera HTTP `X-Employee-Code` contra SQLite y devolviendo errores `401` o `403` cuando un rol no tiene permiso.
  - Expone todos los endpoints `GET`, `POST`, `PUT`, `PATCH` y `DELETE` (detallados en la sección 4).

#### Carpeta `frontend/` (Interfaz Web de 3 Páginas)
- **`frontend/index.html`**: Estructura HTML5 de las 3 pestañas (**1. Insights & Modelo**, **2. Predicción EV**, **3. Gestión de Permisos**) y la barra superior fija con el selector de rol activo.
- **`frontend/styles.css`**: Hoja de estilos moderna con variables CSS (`:root`), diseño adaptable en CSS Grid, tarjetas KPI, barras de progreso, insignias de colores por rol y bloqueos visuales para secciones restringidas.
- **`frontend/app.js`**: Controla la navegación entre páginas, envía la cabecera `X-Employee-Code` en todas las llamadas `fetch()`, dibuja los 4 gráficos de barras con **Chart.js**, muestra el desglose del subsidio y ahorro tras cada predicción y conecta todos los botones CRUD con FastAPI.

#### Archivos en la raíz
- **`pyproject.toml` y `uv.lock`**: Gestionan el entorno reproducible con `uv` y fijan las dependencias (`fastapi`, `uvicorn`, `pydantic`, `requests`, `pandas`, `openpyxl`, `scikit-learn`, `joblib`).
- **`.python-version`**: Indica a `uv` que el proyecto utiliza Python 3.12.
- **`.gitignore`**: Evita subir a GitHub la carpeta `.venv/`, cachés `__pycache__/`, logs y archivos temporales del sistema.
- **`presentación/`**: Carpeta reservada para el archivo PowerPoint de la exposición en clase.

---

## 3. Glosario de Conceptos Básicos de Python y APIs Usados en el Código

Esta sección resume los conceptos clave que aparecen comentados línea por línea en los archivos `.py` para facilitar la defensa oral:

- **Módulo y librería (`import ...` / `from ... import ...`):** Un archivo `.py` con código reutilizable. Por ejemplo, `import requests` importa toda la librería externa para hacer peticiones HTTP, mientras que `from src.db.database import conectar_bd` importa solo una función concreta de nuestro propio proyecto.
- **Constante (`RUTA_BD = "..."`):** Variable escrita en MAYÚSCULAS por convenio para indicar que su valor no debería cambiar durante la ejecución del programa.
- **Función síncrona (`def`) vs asíncrona (`async def`):** Como se explica en el **Taller 4**, las funciones internas normales se definen con `def`, mientras que las rutas de FastAPI se definen con `async def` para que el servidor pueda atender varias peticiones simultáneamente sin bloquearse.
- **Clase (`class`) y herencia (`BaseModel`):** Una clase es un molde o plantilla para crear objetos con una estructura fija. En `main.py`, cuando escribimos `class DatosCliente(BaseModel):`, estamos creando una clase que **hereda** de `BaseModel` (Pydantic), lo que permite a FastAPI validar tipos automáticamente y convertir entre JSON y objeto Python (Taller 6).
- **Instanciar una clase (crear un objeto):** Consiste en llamar al nombre de la clase con paréntesis para crear un objeto real en memoria. Ejemplos en el proyecto:
  - `app = FastAPI(...)` → crea el servidor web.
  - `codificador = OneHotEncoder(...)` → crea el codificador categórico.
  - `modelo = HistGradientBoostingClassifier(...)` → crea el modelo de IA.
  - `df = pd.DataFrame(...)` → crea una tabla de pandas.
- **Llamar a un método (`.metodo()`):** Es ejecutar una acción que pertenece a un objeto concreto. Por ejemplo:
  - `conexion.cursor()`, `cursor.execute(...)`, `conexion.commit()` (métodos de SQLite).
  - `modelo.fit(X_train, y_train)` (entrena el modelo) y `modelo.predict_proba(X)` (calcula probabilidades).
  - `codificador.fit_transform(...)` (aprende categorías y transforma en `train.py`) frente a `codificador.transform(...)` (solo aplica las categorías ya aprendidas en `predict.py`).
  - `cliente.model_dump()` (convierte un objeto `BaseModel` a diccionario Python).
- **Decorador (`@app.get("/ruta")`, `@app.post(...)`):** Anotación colocada justo encima de una función que le indica a FastAPI qué dirección URL y qué verbo HTTP disparan esa función (Taller 4).
- **Formas de enviar datos a una API:**
  - **Path parameter:** dentro de la propia URL (`/api/employees/VEN-001`).
  - **Query parameter:** después de `?` (`/api/insights/clients?city_type=Rural&limit=5`).
  - **Body JSON:** en el cuerpo de la petición `POST`, `PUT` o `PATCH`, validado por `BaseModel`.
  - **Header (cabecera HTTP):** metadato enviado junto a la petición; aquí usamos `X-Employee-Code` para identificar al empleado activo.
- **Control de errores (`try / except` y `HTTPException`):** En `external_apis.py`, `try / except` captura fallos de red para usar valores de respaldo sin detener el programa; en `main.py`, `raise HTTPException(status_code=403, detail=...)` devuelve respuestas HTTP estándar (`400`, `401`, `403`, `404`, `409`).
- **Consultas SQL parametrizadas (`?`):** En lugar de pegar texto del usuario directamente en la consulta SQL, usamos marcadores `?` y pasamos los valores en una tupla; así SQLite protege automáticamente frente a errores de comillas e inyección SQL.

---

## 4. Endpoints de la API y Matriz de Permisos (RBAC)

### Matriz de roles iniciales en SQLite (`employees`)

| Código | Nombre | Departamento | Puesto | `can_use_model` | `can_manage_permissions` |
| --- | --- | --- | --- | :---: | :---: |
| `GER-001` | Carlos Mendoza | Gerencia | Gerente | Sí | Sí |
| `VEN-001` | Laura Gómez | Ventas | Comercial | Sí | No |
| `RRH-001` | Elena Ruiz | RRHH | Responsable RRHH | No | Sí |
| `TAL-001` | Javier López | Taller | Mecánico | No | No |

### Resumen de rutas HTTP

| Verbo | Ruta | Permiso RBAC | Descripción |
| --- | --- | --- | --- |
| `GET` | `/` | Público | Sirve la interfaz web (`frontend/index.html`) |
| `GET` | `/api/health` | Público | Estado de la API, conteos en SQLite y estado de APIs externas |
| `GET` | `/api/enrichment/rates` | Público | Tipo de cambio USD→EUR y precio PVPC actual (€/kWh) |
| `GET` | `/api/model/metrics` | Público | Métricas de validación comparativa de los 3 modelos |
| `GET` | `/api/insights/overview` | Público | KPIs agregados y tasas de conversión para los gráficos |
| `GET` | `/api/insights/clients` | Público | Consulta filtrada de clientes por *query params* (escala real) |
| `GET` | `/api/employees` | Público | Lista todos los empleados y sus permisos |
| `GET` | `/api/employees/{employee_code}` | Público | Consulta un empleado por código |
| `POST` | `/api/employees` | `permisos` | Crea un nuevo empleado (Gerente / RRHH) |
| `PUT` | `/api/employees/{employee_code}` | `permisos` | Modifica datos o permisos de un empleado (Gerente / RRHH) |
| `DELETE` | `/api/employees/{employee_code}` | `permisos` | Elimina un empleado (Gerente / RRHH) |
| `GET` | `/api/predictions` | `modelo` | Lista el historial de predicciones (Gerente / Ventas) |
| `POST` | `/api/predictions` | `modelo` | Enriquece, calcula subsidio 0–5, predice con IA y guarda log |
| `PATCH` | `/api/predictions/{id}/confirm` | `modelo` | Confirma compra real (`Yes`/`No`) y persiste el lead en `clients` |
| `DELETE` | `/api/predictions/{id}` | `modelo` | Elimina una predicción (y su lead asociado si es `'dealership'`) |
| `POST` | `/api/model/retrain` | `modelo` | Reentrena los 3 modelos con los nuevos leads confirmados y recarga `.pkl` |

---

## 5. Puesta en Marcha Paso a Paso

Desde la carpeta del proyecto (`c:\Antigravity\Visual_Studio\Final_Big_Data`):

1. **Instalar/sincronizar el entorno virtual con `uv`:**
   ```powershell
   uv sync
   ```

2. **(Opcional — ya ejecutado) Volcar el Excel original a SQLite:**
   ```powershell
   uv run python -m src.db.ingest
   ```

3. **(Opcional — ya ejecutado) Generar el informe EDA:**
   ```powershell
   uv run python -m src.ml.eda
   ```

4. **(Opcional — ya ejecutado) Entrenar y validar los 3 modelos:**
   ```powershell
   uv run python -m src.ml.train
   ```

5. **Arrancar el servidor web y la API REST:**
   ```powershell
   uv run uvicorn src.api.main:app --reload
   ```

6. **Abrir en el navegador:**
   - **Aplicación web (3 páginas):** `http://127.0.0.1:8000`
   - **Documentación interactiva Swagger:** `http://127.0.0.1:8000/docs`
   - **Documentación alternativa ReDoc:** `http://127.0.0.1:8000/redoc`
