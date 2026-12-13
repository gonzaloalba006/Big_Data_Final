# ==============================================================================
# ARCHIVO: src/ml/predict.py
# FUNCIÓN: Carga desde disco el codificador (onehotencoder.pkl) y el modelo
#          entrenado (modelo_ev.pkl) con joblib y realiza predicciones individuales
#          para clientes nuevos (siguiendo exactamente el patrón del Taller 7).
# ==============================================================================

# Importamos 'json' para leer el nombre del modelo ganador desde models/metrics.json
import json
# Importamos 'joblib' para cargar en memoria los objetos guardados (.pkl)
import joblib
# Importamos 'pandas' con el alias 'pd' para construir el DataFrame de 1 fila del cliente nuevo
import pandas as pd

# Importamos desde 'src.ml.train' las listas de columnas y las rutas para garantizar que coincidan al 100%
from src.ml.train import (
    COL_CATEGORICAS,
    COL_NUMERICAS,
    RUTA_CODIFICADOR,
    RUTA_METRICAS,
    RUTA_MODELO,
)

# Variables globales del módulo: empiezan vacías (None) y se cargan una sola vez en memoria RAM
# Así evitamos volver a leer el disco duro en cada predicción que llega a la API
codificador = None
modelo = None
nombre_modelo = "HistGradientBoosting"


# Definimos la función 'recargar_modelo' que carga (o actualiza tras un reentrenamiento) los artefactos desde disco
def recargar_modelo():
    # Docstring descriptivo
    """Carga (o recarga tras reentrenar) el codificador y el modelo desde disco."""
    # La palabra clave 'global' avisa a Python de que vamos a modificar las variables globales definidas arriba
    global codificador, modelo, nombre_modelo

    # Llamamos a 'joblib.load()' para recuperar de disco el objeto OneHotEncoder entrenado
    codificador = joblib.load(RUTA_CODIFICADOR)
    # Llamamos a 'joblib.load()' para recuperar de disco el objeto del modelo clasificador ganador
    modelo = joblib.load(RUTA_MODELO)

    # Intentamos leer models/metrics.json para obtener el nombre actualizado del modelo ganador
    try:
        # Abrimos el archivo JSON en modo lectura ("r")
        with open(RUTA_METRICAS, "r", encoding="utf-8") as f:
            # Convertimos el texto JSON en un diccionario de Python con 'json.load(f)'
            metricas = json.load(f)
            # Leemos la clave "best_model" con '.get()' usando un valor por defecto si faltara
            nombre_modelo = metricas.get("best_model", "HistGradientBoosting")
    # Si el archivo JSON no existe o falla al leerse, usamos el nombre por defecto sin romper la ejecución
    except Exception:
        nombre_modelo = "HistGradientBoosting"


# Definimos la función 'predecir_cliente' que recibe un diccionario con las 13 variables del cliente en escala real
def predecir_cliente(datos_cliente):
    # Docstring explicativo
    """Recibe un diccionario con las 13 variables del cliente y devuelve la predicción."""
    # Si es la primera predicción desde que arrancó el servidor, cargamos el modelo y codificador en memoria
    if modelo is None or codificador is None:
        recargar_modelo()

    # Instanciamos un DataFrame de pandas de 1 sola fila envolviendo el diccionario dentro de una lista: [datos_cliente]
    pred_data = pd.DataFrame([datos_cliente])

    # Aplicamos el método '.transform()' (NUNCA fit_transform) del codificador entrenado a las columnas categóricas
    nuevo_codificado = codificador.transform(pred_data[COL_CATEGORICAS])
    # Recuperamos exactamente los mismos nombres de columnas binarias que se usaron al entrenar
    columnas_ohe = codificador.get_feature_names_out(COL_CATEGORICAS)
    # Convertimos la matriz numpy resultante en un DataFrame de pandas llamado 'df_nuevo_codificado'
    df_nuevo_codificado = pd.DataFrame(nuevo_codificado, columns=columnas_ohe)

    # Unimos horizontalmente (axis=1) las 7 columnas numéricas con las columnas categóricas codificadas
    # Así garantizamos exactamente el mismo orden y formato de columnas que recibió el modelo en .fit()
    pred_data_final = pd.concat(
        [pred_data[COL_NUMERICAS].reset_index(drop=True), df_nuevo_codificado],
        axis=1,
    )

    # Llamamos al método '.predict_proba()' del modelo sobre la fila preparada; [0] extrae el primer (y único) resultado
    # Devuelve un array con dos probabilidades: índice [0] = probabilidad de "No", índice [1] = probabilidad de "Yes"
    probabilidades = modelo.predict_proba(pred_data_final)[0]
    # Convertimos la probabilidad de "No" a float estándar de Python y redondeamos a 4 decimales
    prob_no = round(float(probabilidades[0]), 4)
    # Convertimos la probabilidad de "Yes" a float estándar de Python y redondeamos a 4 decimales
    prob_si = round(float(probabilidades[1]), 4)

    # Aplicamos el umbral de decisión clásico (0.5 = 50%) para emitir la etiqueta final
    if prob_si >= 0.5:
        prediccion = "Yes"
    else:
        prediccion = "No"

    # Devolvemos un diccionario limpio y serializable a JSON para la respuesta de FastAPI
    return {
        "predicted_will_buy": prediccion,
        "probability_yes": prob_si,
        "probability_no": prob_no,
        "model_name": nombre_modelo,
    }
