# Guía de Estudio — Cómo Entender y Defender el Proyecto

Esta guía está pensada para que entiendas todo el proyecto **de menos a más**, sin abrumarte con detalles técnicos ni código. El secreto es seguir el **orden natural en el que viajan los datos**: desde que entran del Excel hasta que se ven en la pantalla web.

---

## 1. La idea global en 1 minuto (sin código)

Imagina el concesionario como una **fábrica con 4 estaciones**:
1. **El Almacén (`src/db/`):** Guarda todos los datos (los 668.665 clientes históricos, los 4 empleados con sus permisos y el historial de predicciones) en una base de datos SQLite para que todo vaya rápido.
2. **Los Ayudantes (`src/services/`):** Hacen dos tareas concretas antes de predecir: consultan internet para pasar dólares a euros y ver el precio de la luz, y calculan con puntos (0 a 5) si el cliente merece subvención.
3. **El Cerebro (`src/ml/`):** Analiza los datos, entrena 3 modelos de Inteligencia Artificial, elige el mejor y lo deja guardado para predecir si un cliente nuevo comprará un coche eléctrico.
4. **El Recepcionista y la Tienda (`src/api/` + `frontend/`):** La API recibe las peticiones, comprueba quién tiene permiso (Gerente, Ventas, RRHH o Mecánico), coordina a los ayudantes y al cerebro, y muestra los resultados en la web de 3 páginas.

---

## 2. Orden exacto de archivos para estudiar

Sigue este orden de lectura. No intentes entender todo el proyecto de golpe; ve bloque por bloque:

### Bloque 1: La visión general (10 minutos)
1. **[README.md](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/README.md)**
   - **Por qué empezar aquí:** Te da el mapa completo de carpetas, el marco CRISP-DM y la tabla de permisos de los 4 empleados.
   - **Qué debes quedarte de este archivo:** Qué hace cada carpeta y qué puede hacer cada rol (Gerente, Ventas, RRHH, Mecánico).

---

### Bloque 2: Dónde viven los datos (15 minutos)
2. **[src/db/database.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/db/database.py)**
   - **Por qué va primero en el código:** Es la base de todo. Define las 3 tablas del sistema (`clients`, `employees` y `predictions_log`) y los 4 usuarios iniciales.
   - **Qué debes quedarte:** Cómo se conectan las 3 tablas y por qué usamos SQLite en lugar de sobrescribir el Excel.
3. **[src/db/ingest.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/db/ingest.py)**
   - **Por qué va después:** Es el script que coge el Excel original (`Proyecto_Final.xlsx`) y lo mete dentro de la tabla `clients` de SQLite una sola vez.
   - **Qué debes quedarte:** Que solo se ejecuta al principio para cargar los 668.665 registros y crear índices para que las búsquedas sean rápidas.

---

### Bloque 3: Las reglas de negocio y APIs externas (20 minutos)
4. **[src/services/external_apis.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/services/external_apis.py)**
   - **Por qué estudiarlo ahora:** Es muy corto y fácil de seguir. Hace exactamente lo mismo que en los Talleres 1 y 2: pide datos a dos APIs públicas (dólar a euro y precio de la luz) y calcula cuánto ahorra un eléctrico frente a un coche de gasolina.
   - **Qué debes quedarte:** Qué pasa si falla internet en la defensa (usa valores de respaldo automáticos para no colgarse nunca).
5. **[src/services/subsidy.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/services/subsidy.py)**
   - **Por qué estudiarlo ahora:** Es pura lógica de negocio (solo `if / elif / else`). Sustituye el campo `Subsidy_Available` del formulario por una puntuación transparente de 0 a 5 puntos.
   - **Qué debes quedarte:** Los 4 criterios que suman puntos y que con 3 o más puntos se concede el subsidio (`Yes`).

---

### Bloque 4: La Inteligencia Artificial — CRISP-DM (30 minutos)
6. **[src/ml/eda.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/ml/eda.py)**
   - **Por qué va primero en ML:** Antes de entrenar, hay que entender los datos. Este archivo descubre dos cosas clave: que 3 columnas vienen multiplicadas por 10 y que solo el 17,46% de los clientes compra EV (datos desbalanceados).
   - **Qué debes quedarte:** Cómo justificamos limpiar los datos (÷10) y por qué no basta con mirar solo el *Accuracy*.
7. **[src/ml/train.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/ml/train.py)**
   - **Por qué va después:** Limpia las 3 columnas, convierte los textos a números (`OneHotEncoder`), divide los datos 80/20, entrena 3 modelos y guarda el ganador (`HistGradientBoosting`) junto con el codificador.
   - **Qué debes quedarte:** Que sigue el esquema del Taller 7, que usa `ROC-AUC` para elegir el mejor modelo y que guarda dos archivos `.pkl` en `models/`.
8. **[src/ml/predict.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/ml/predict.py)**
   - **Por qué cierra el bloque ML:** Es el archivo que usa el concesionario en el día a día. Carga los `.pkl` guardados y predice para un cliente nuevo.
   - **Qué debes quedarte:** La diferencia clave entre entrenar (`fit_transform`) y predecir (`transform`).

---

### Bloque 5: El director de orquesta y la web (30 minutos)
9. **[src/api/main.py](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/src/api/main.py)**
   - **Por qué dejarlo para el final del backend:** Porque **junta todo lo anterior**. Si ya entiendes los bloques 2, 3 y 4, aquí solo verás cómo cada ruta URL (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) llama a las funciones que ya conoces.
   - **Qué debes quedarte:**
     - Cómo funciona `comprobar_permiso()` (RBAC) mirando quién hace la petición.
     - El flujo de `POST /api/predictions`: **Permiso → APIs externas → Subsidio → Modelo IA → Guardar en SQLite**.
     - Cómo `PATCH /confirm` guarda los clientes reales confirmados para luego poder reentrenar (`POST /api/model/retrain`).
10. **[frontend/index.html](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/frontend/index.html) y [frontend/app.js](file:///c:/Antigravity/Visual_Studio/Final_Big_Data/frontend/app.js)** *(opcional, solo por encima)*
    - **Qué debes quedarte:** Que `index.html` dibuja las 3 pestañas y `app.js` simplemente pulsa los botones y llama a las rutas de `main.py` enviando el código del usuario activo. *(No necesitas memorizar `styles.css`)*.

---

## 3. Cómo usar los comentarios que ya tienes en los archivos

Todos los archivos `.py` tienen **una línea de explicación encima de cada línea de código**. Cuando abras un archivo siguiendo el orden de esta guía:
1. Lee primero solo los comentarios en verde (`# ...`) de arriba a abajo, como si fueran un cuento.
2. Cuando entiendas la historia de ese archivo, vuelve a leerlo fijándote en qué función o librería ejecuta cada paso.
