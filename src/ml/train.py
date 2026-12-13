
import json
import os
import time
from datetime import datetime, timezone

import joblib
import pandas as pd
# Importamos dos clases de modelos basados en árboles del submódulo 'sklearn.ensemble'
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
# Importamos la clase del modelo lineal de clasificación 'LogisticRegression' desde 'sklearn.linear_model'
from sklearn.linear_model import LogisticRegression
# Importamos las funciones de evaluación de modelos de clasificación desde 'sklearn.metrics'
from sklearn.metrics import (
    accuracy_score,     # Porcentaje total de aciertos
    confusion_matrix,   # Matriz [[Verdaderos Negativos, Falsos Positivos], [Falsos Negativos, Verdaderos Positivos]]
    f1_score,           # Media armónica entre Precision y Recall
    precision_score,    # De los que predijo como 'Yes', cuántos compraron realmente
    recall_score,       # De los que compraron realmente, cuántos logró detectar el modelo
    roc_auc_score,      # Área bajo la curva ROC (capacidad global de separar compradores y no compradores)
)
# Importamos la función 'train_test_split' para dividir el dataset en entrenamiento y prueba
from sklearn.model_selection import train_test_split
# Importamos la clase 'OneHotEncoder' para convertir texto categórico en columnas 0/1 
from sklearn.preprocessing import OneHotEncoder
# Importamos nuestra función 'conectar_bd' para leer los clientes desde SQLite
from src.db.database import conectar_bd

# La ruta donde se guardará el objeto codificador OneHotEncoder
RUTA_CODIFICADOR = "models/onehotencoder.pkl"
# La ruta donde se guardará el objeto del modelo ganador entrenado
RUTA_MODELO = "models/modelo_ev.pkl"
# La ruta del fichero JSON que almacena todas las métricas de validación
RUTA_METRICAS = "models/metrics.json"

# Lista con las 7 variables numéricas de entrada del modelo
COL_NUMERICAS = [
    "Age",
    "Annual_Income_USD",
    "Daily_Commute_km",
    "Number_of_Cars_Owned",
    "Charging_Stations_Near_Home",
    "Charging_Stations_Near_Work",
    "Environmental_Concern_Level",
]

# Lista con las 6 variables categóricas de entrada que se codificarán con OneHotEncoder
COL_CATEGORICAS = [
    "Gender",
    "City_Type",
    "Current_Car_Type",
    "Home_Charging_Possible",
    "Subsidy_Available",
    "Range_Anxiety_Level",
]


# Definimos la función 'entrenar_y_guardar_modelo' (puede ejecutarse desde terminal o desde la API al reentrenar)
def entrenar_y_guardar_modelo():
    # --- PASO 1: CARGA DE DATOS DESDE SQLITE ---
    conexion = conectar_bd()
    # Leemos solo filas con etiqueta confirmada ('Yes' o 'No') en un DataFrame 'df' mediante SQL
    df = pd.read_sql_query(
        "SELECT * FROM clients WHERE Will_Buy_EV IN ('Yes', 'No')",
        conexion,
    )
    conexion.close()

    # --- PASO 2: PREPARACIÓN DE DATOS (CORRECCIÓN DE ESCALAS ×10 DETECTADAS EN EL EDA) ---
    df["Annual_Income_USD"] = df["Annual_Income_USD"] / 10
    df["Daily_Commute_km"] = df["Daily_Commute_km"] / 10
    df["Environmental_Concern_Level"] = df["Environmental_Concern_Level"] / 10

    # --- PASO 3: CODIFICACIÓN ONE-HOT DE VARIABLES CATEGÓRICAS (EXACTO AL TALLER 7) ---
    # Instanciamos un objeto de la clase 'OneHotEncoder':
    # sparse_output=False devuelve una matriz normal (no dispersa) y handle_unknown="ignore" evita fallos ante categorías nuevas
    codificador = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
    # Llamamos al método '.fit_transform()' del objeto 'codificador': aprende las categorías y las transforma a 0/1
    categoricos_codificados = codificador.fit_transform(df[COL_CATEGORICAS])
    # Llamamos al método '.get_feature_names_out()' para obtener los nombres de las nuevas columnas binarias
    columnas_ohe = codificador.get_feature_names_out(COL_CATEGORICAS)
    # Instanciamos un nuevo objeto 'pd.DataFrame' con la matriz numérica y los nombres de columnas recién creados
    df_codificado = pd.DataFrame(categoricos_codificados, columns=columnas_ohe)

    # Concatenamos horizontalmente (axis=1) las columnas numéricas (con índice reiniciado) y las categóricas codificadas
    # Así obtenemos 'X' (matriz de características listas para cualquier algoritmo de scikit-learn)
    X = pd.concat([df[COL_NUMERICAS].reset_index(drop=True), df_codificado], axis=1)
    # Creamos la variable objetivo 'y' (Series de pandas): 1 si compró EV ("Yes"), 0 si no ("No")
    y = (df["Will_Buy_EV"] == "Yes").astype(int)

    # --- PASO 4: DIVISIÓN ENTRENAMIENTO / TEST (80% / 20%) ---
    # Llamamos a 'train_test_split()' para separar los datos y desempaquetamos los 4 resultados en 4 variables
    # test_size=0.2 deja un 20% para evaluar, random_state=42 fija la aleatoriedad y stratify=y mantiene el 17,46% de positivos
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # --- PASO 5: DEFINICIÓN DE LOS 3 MODELOS CANDIDATOS ---
    # Creamos un diccionario donde cada clave es el nombre del algoritmo y cada valor es una instancia (objeto) de su clase
    modelos = {
        # Instancia de la clase LogisticRegression: modelo lineal clásico, con class_weight="balanced" por el desbalanceo
        "LogisticRegression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=42
        ),
        # Instancia de la clase HistGradientBoostingClassifier: árboles potenciados por gradiente muy rápidos y precisos
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=200, max_depth=8, class_weight="balanced", random_state=42
        ),
        # Instancia de la clase RandomForestClassifier: bosque de 80 árboles de decisión en paralelo (n_jobs=-1 usa todos los núcleos)
        "RandomForest": RandomForestClassifier(
            n_estimators=80,
            max_depth=14,
            min_samples_leaf=10,
            class_weight="balanced",
            n_jobs=-1,
            random_state=42,
        ),
    }

    # Diccionario vacío donde guardaremos las métricas obtenidas por cada uno de los 3 modelos
    resultados = {}
    # Variable texto para recordar el nombre del modelo ganador
    mejor_nombre = ""
    # Variable numérica inicializada en -1.0 para ir comparando y guardando el mejor ROC-AUC encontrado
    mejor_auc = -1.0
    # Variable inicializada en None que almacenará el objeto del modelo ganador
    mejor_modelo = None

    # --- PASO 6: BUCLE DE ENTRENAMIENTO Y EVALUACIÓN EN TEST ---
    # El método '.items()' del diccionario 'modelos' nos entrega en cada vuelta del 'for' la pareja (nombre, objeto_modelo)
    for nombre, modelo in modelos.items():
        # Informamos por consola qué modelo empieza a entrenarse
        print(f"Entrenando {nombre}...")
        # Guardamos el instante de inicio para medir cuánto tarda el entrenamiento
        inicio = time.time()
        # Llamamos al método '.fit(X_train, y_train)' del objeto 'modelo' para entrenarlo con el 80% de los datos
        modelo.fit(X_train, y_train)
        # Calculamos el tiempo transcurrido en segundos redondeado a 2 decimales
        tiempo = round(time.time() - inicio, 2)

        # Llamamos al método '.predict(X_test)' para obtener las predicciones 0/1 sobre el 20% de test
        y_pred = modelo.predict(X_test)
        # Llamamos al método '.predict_proba(X_test)' y tomamos la columna [:, 1] (probabilidad de clase 1 = 'Yes')
        y_prob = modelo.predict_proba(X_test)[:, 1]

        # Calculamos las 5 métricas numéricas comparando la realidad (y_test) con lo predicho (y_pred / y_prob)
        acc = round(float(accuracy_score(y_test, y_pred)), 4)
        prec = round(float(precision_score(y_test, y_pred, zero_division=0)), 4)
        rec = round(float(recall_score(y_test, y_pred, zero_division=0)), 4)
        f1 = round(float(f1_score(y_test, y_pred, zero_division=0)), 4)
        auc = round(float(roc_auc_score(y_test, y_prob)), 4)
        # Calculamos la matriz de confusión y la convertimos de array numpy a lista de Python con '.tolist()' para guardarla en JSON
        matriz = confusion_matrix(y_test, y_pred).tolist()

        # Guardamos todas las métricas de este modelo dentro del diccionario 'resultados' bajo su clave 'nombre'
        resultados[nombre] = {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1": f1,
            "roc_auc": auc,
            "confusion_matrix": matriz,
            "train_time_sec": tiempo,
        }

        # Mostramos por consola el resumen de métricas del modelo recién evaluado
        print(
            f"  -> Acc={acc} | Prec={prec} | Rec={rec} | F1={f1} | AUC={auc} ({tiempo} s)"
        )

        # Comparamos si el ROC-AUC de este modelo supera al mejor encontrado hasta ahora
        if auc > mejor_auc:
            # Si es mejor, actualizamos las tres variables del ganador
            mejor_auc = auc
            mejor_nombre = nombre
            mejor_modelo = modelo

    # --- PASO 7: PERSISTENCIA DEL CODIFICADOR, DEL MODELO Y DE LAS MÉTRICAS ---
    # Nos aseguramos de que la carpeta 'models' exista en disco
    os.makedirs("models", exist_ok=True)
    # Llamamos a 'joblib.dump()' para guardar el objeto 'codificador' en models/onehotencoder.pkl (como en Taller 7)
    joblib.dump(codificador, RUTA_CODIFICADOR)
    # Llamamos a 'joblib.dump()' con compresión (compress=3) para guardar el objeto 'mejor_modelo' ocupando muy poco espacio
    joblib.dump(mejor_modelo, RUTA_MODELO, compress=3)

    # Construimos el diccionario resumen completo con fecha UTC, tamaños de train/test, ganador y comparativa
    resumen = {
        # Llamamos a datetime.now(timezone.utc).isoformat() para generar una fecha estándar ISO-8601 en texto
        "trained_at": datetime.now(timezone.utc).isoformat(),
        # Número total de filas utilizadas
        "total_rows": len(df),
        # Número de filas usadas en entrenamiento (80%)
        "n_train": len(X_train),
        # Número de filas usadas en validación/test (20%)
        "n_test": len(X_test),
        # Porcentaje real de compradores ('Yes') en el dataset
        "positive_rate_pct": round(float(y.mean() * 100), 2),
        # Nombre del modelo con mayor ROC-AUC
        "best_model": mejor_nombre,
        # Lista completa de las 13 variables de entrada
        "feature_columns": COL_NUMERICAS + COL_CATEGORICAS,
        # Diccionario con las métricas detalladas de los 3 modelos
        "models": resultados,
    }

    # Abrimos 'models/metrics.json' en modo escritura ("w") y volcamos el diccionario 'resumen' en formato JSON bonito (indent=2)
    with open(RUTA_METRICAS, "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)

    # Imprimimos por consola el modelo ganador y las rutas donde quedaron guardados los ficheros
    print(f"\nModelo ganador: {mejor_nombre} (ROC-AUC={mejor_auc})")
    print(f"Codificador guardado en: {RUTA_CODIFICADOR}")
    print(f"Modelo guardado en: {RUTA_MODELO}")
    # Devolvemos el diccionario 'resumen' (muy útil cuando esta función es llamada desde el endpoint POST /api/model/retrain)
    return resumen


# Si lanzamos este archivo directamente ('uv run python -m src.ml.train'), ejecutamos el entrenamiento completo
if __name__ == "__main__":
    entrenar_y_guardar_modelo()
