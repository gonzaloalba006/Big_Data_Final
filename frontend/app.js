// ==============================================================================
// ARCHIVO: frontend/app.js
// FUNCIÓN: Lógica JavaScript del navegador. Gestiona la navegación entre las
//          3 páginas, el selector de rol RBAC, los gráficos con Chart.js y todas
//          las llamadas HTTP (GET, POST, PUT, PATCH, DELETE) hacia FastAPI.
// ==============================================================================

// Objeto global 'state' que almacena en memoria el estado actual de la aplicación web
const state = {
  // Lista de empleados cargada desde GET /api/employees
  employees: [],
  // Código del empleado actualmente seleccionado en la barra superior (por defecto el Gerente)
  activeEmployeeCode: "GER-001",
  // Diccionario con las instancias activas de Chart.js para poder destruirlas antes de redibujar
  charts: {},
};

// Función flecha abreviada '$' que busca y devuelve un elemento HTML por su atributo 'id'
const $ = (id) => document.getElementById(id);

// Función 'showToast': muestra un aviso flotante temporal en la esquina inferior derecha
function showToast(message, type = "info") {
  // Obtenemos el contenedor HTML del aviso
  const toast = $("toast");
  // Insertamos el texto del mensaje de forma segura con 'textContent'
  toast.textContent = message;
  // Aplicamos la clase visual según el tipo ('info', 'success' o 'error')
  toast.className = `toast ${type}`;
  // Quitamos la clase 'hidden' para hacerlo visible
  toast.classList.remove("hidden");
  // Si había un temporizador anterior activo, lo cancelamos para que no se cierre antes de tiempo
  clearTimeout(window.__toastTimer);
  // Programamos que vuelva a ocultarse automáticamente pasados 3600 milisegundos (3,6 segundos)
  window.__toastTimer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 3600);
}

// Función asíncrona 'apiFetch': envoltorio centralizado alrededor de fetch() para hablar con FastAPI
async function apiFetch(url, options = {}) {
  // Construimos las cabeceras HTTP adjuntando siempre el tipo JSON y el código del empleado activo
  const headers = {
    "Content-Type": "application/json",
    "X-Employee-Code": state.activeEmployeeCode,
    // Combinamos cualquier cabecera extra que se haya pasado en 'options.headers'
    ...(options.headers || {}),
  };

  // Lanzamos la petición HTTP real hacia nuestro servidor FastAPI y esperamos ('await') la respuesta
  const resp = await fetch(url, { ...options, headers });
  // Intentamos leer el cuerpo JSON de la respuesta (si estuviera vacío devolvemos {})
  const data = await resp.json().catch(() => ({}));
  // Si el código HTTP indica error (400, 401, 403, 404, 409, 500), lanzamos un Error con el mensaje 'detail' de FastAPI
  if (!resp.ok) {
    throw new Error(data.detail || `Error HTTP ${resp.status}`);
  }
  // Si todo fue bien (200/201), devolvemos el objeto JSON ya parseado
  return data;
}

// Función auxiliar 'getActiveEmployee': busca en state.employees el objeto del empleado seleccionado
function getActiveEmployee() {
  return state.employees.find((e) => e.employee_code === state.activeEmployeeCode);
}

// Función 'updateRoleUI': actualiza insignias y bloqueos visuales según los permisos del usuario activo
function updateRoleUI() {
  // Recuperamos el objeto del empleado seleccionado
  const emp = getActiveEmployee();
  const badges = $("roleBadges");
  // Si todavía no hay empleados cargados, vaciamos las insignias y salimos
  if (!emp) {
    badges.innerHTML = "";
    return;
  }

  // Pintamos las 2 insignias de permiso en la cabecera (verde/azul si tiene permiso, gris si no)
  badges.innerHTML = `
    <span class="badge ${emp.can_use_model ? "badge-success" : "badge-muted"}">
      ${emp.can_use_model ? "Uso Modelo: Sí" : "Uso Modelo: No"}
    </span>
    <span class="badge ${emp.can_manage_permissions ? "badge-info" : "badge-muted"}">
      ${emp.can_manage_permissions ? "Gestión Permisos: Sí" : "Gestión Permisos: No"}
    </span>
  `;

  // En Página 2 (Predicción): mostramos el banner rojo y deshabilitamos el contenido si NO tiene can_use_model
  $("predictGuardBanner").classList.toggle("hidden", emp.can_use_model);
  $("predictContent").classList.toggle("disabled-section", !emp.can_use_model);
  $("retrainBtn").disabled = !emp.can_use_model;

  // En Página 3 (Permisos): mostramos el banner rojo y deshabilitamos la gestión si NO tiene can_manage_permissions
  $("permissionsGuardBanner").classList.toggle("hidden", emp.can_manage_permissions);
  $("permissionsContent").classList.toggle("disabled-section", !emp.can_manage_permissions);

  // Si el usuario tiene permiso de modelo, cargamos el historial de predicciones desde la API
  if (emp.can_use_model) {
    loadPredictionsHistory();
  } else {
    // Si no tiene permiso (ej. Mecánico o RRHH), mostramos un aviso sin lanzar una petición 403 innecesaria
    $("predictionsTableBody").innerHTML =
      '<tr><td colspan="8" class="muted">Sin permiso para consultar historial de predicciones.</td></tr>';
  }
}

// Función 'setupNavigation': conecta los 3 botones superiores con sus respectivas secciones HTML
function setupNavigation() {
  // Recorremos todos los botones con clase '.nav-tab'
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    // Al hacer clic en una pestaña:
    btn.addEventListener("click", () => {
      // Quitamos la clase 'active' de todos los botones y de todas las páginas
      document.querySelectorAll(".nav-tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
      // Marcamos como activa solo la pestaña pulsada y mostramos su sección correspondiente
      btn.classList.add("active");
      $(`page-${btn.dataset.page}`).classList.add("active");
    });
  });
}

// Función 'renderBarChart': crea o reemplaza un gráfico de barras de Chart.js en un <canvas> concreto
function renderBarChart(canvasId, labels, values, labelTitle, color) {
  // Obtenemos el contexto gráfico 2D del elemento <canvas>
  const ctx = $(canvasId).getContext("2d");
  // Si ya existía un gráfico dibujado en este lienzo, lo destruimos para evitar solapamientos
  if (state.charts[canvasId]) {
    state.charts[canvasId].destroy();
  }
  // Instanciamos un nuevo objeto de la clase 'Chart' (librería Chart.js)
  state.charts[canvasId] = new Chart(ctx, {
    // Tipo de gráfico: barras verticales
    type: "bar",
    data: {
      // Etiquetas del eje X
      labels,
      datasets: [
        {
          // Nombre de la serie y valores porcentuales del eje Y
          label: labelTitle,
          data: values,
          backgroundColor: color,
          borderRadius: 6,
        },
      ],
    },
    options: {
      // El gráfico se adapta al tamaño de la tarjeta
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          // El eje Y empieza siempre en 0%
          beginAtZero: true,
          // Añadimos el símbolo '%' a cada marca del eje vertical
          ticks: { callback: (val) => `${val}%` },
        },
      },
    },
  });
}

// Función asíncrona 'loadInsightsAndMetrics': rellena toda la Página 1 llamando a 2 endpoints GET en paralelo
async function loadInsightsAndMetrics() {
  try {
    // Promise.all lanza simultáneamente ambas peticiones GET y espera a que las dos respondan
    const [overview, metrics] = await Promise.all([
      apiFetch("/api/insights/overview"),
      apiFetch("/api/model/metrics"),
    ]);

    // Desestructuramos los 3 bloques devueltos por /api/insights/overview
    const { kpis, rates, breakdowns } = overview;
    // Rellenamos las 4 tarjetas KPI con formato numérico español (puntos de miles)
    $("kpiTotalClients").textContent = kpis.total_clients.toLocaleString("es-ES");
    $("kpiDealershipLeads").textContent = `Leads concesionario: ${kpis.dealership_leads}`;
    $("kpiConversionRate").textContent = `${kpis.conversion_rate_pct}%`;
    $("kpiTotalYes").textContent = `Compradores: ${kpis.total_yes.toLocaleString("es-ES")}`;
    $("kpiAvgIncomeEur").textContent = `${kpis.avg_income_eur.toLocaleString("es-ES")} €`;
    $("kpiAvgIncomeUsd").textContent =
      `USD: $${kpis.avg_income_usd.toLocaleString("es-ES")} · Recorrido medio: ${kpis.avg_commute_km} km/día`;

    // Mostramos los valores actuales de las APIs externas junto a si vinieron en vivo ('live') o respaldo ('fallback')
    $("kpiElectricity").textContent = `${rates.electricity_eur_kwh.price_eur_kwh.toFixed(4)} €/kWh (${rates.electricity_eur_kwh.source})`;
    $("kpiExchangeRate").textContent =
      `USD→EUR: ${rates.usd_eur.rate.toFixed(4)} (${rates.usd_eur.source})`;

    // Dibujamos los 4 gráficos de barras usando nuestra función auxiliar 'renderBarChart'
    renderBarChart(
      "chartEnv",
      breakdowns.environmental_concern.map((d) => `Nivel ${d.category}`),
      breakdowns.environmental_concern.map((d) => d.yes_rate_pct),
      "% Compra EV",
      "#0f766e"
    );
    renderBarChart(
      "chartSubsidy",
      breakdowns.subsidy_available.map((d) => `Subsidio: ${d.category}`),
      breakdowns.subsidy_available.map((d) => d.yes_rate_pct),
      "% Compra EV",
      "#2563eb"
    );
    renderBarChart(
      "chartCity",
      breakdowns.city_type.map((d) => d.category),
      breakdowns.city_type.map((d) => d.yes_rate_pct),
      "% Compra EV",
      "#0891b2"
    );
    renderBarChart(
      "chartAnxiety",
      breakdowns.range_anxiety.map((d) => d.category),
      breakdowns.range_anxiety.map((d) => d.yes_rate_pct),
      "% Compra EV",
      "#d97706"
    );

    // Rellenamos la insignia del modelo ganador y los metadatos del split 80/20
    $("bestModelBadge").textContent = `Ganador: ${metrics.best_model}`;
    $("modelTrainedMeta").textContent =
      `Train: ${metrics.n_train.toLocaleString("es-ES")} | Test: ${metrics.n_test.toLocaleString("es-ES")} | Positivos: ${metrics.positive_rate_pct}%`;

    // Construimos las filas HTML de la tabla comparativa recorriendo Object.entries(metrics.models)
    const tbody = $("metricsTableBody");
    tbody.innerHTML = Object.entries(metrics.models)
      .map(([name, m]) => {
        // Resaltamos en verde la fila que coincida con metrics.best_model
        const isWinner = name === metrics.best_model;
        return `
          <tr class="${isWinner ? "winner-row" : ""}">
            <td>${name} ${isWinner ? "★" : ""}</td>
            <td>${m.accuracy.toFixed(4)}</td>
            <td>${m.precision.toFixed(4)}</td>
            <td>${m.recall.toFixed(4)}</td>
            <td>${m.f1.toFixed(4)}</td>
            <td>${m.roc_auc.toFixed(4)}</td>
            <td>${m.train_time_sec}</td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    // Si falla alguna petición, mostramos el error en un aviso rojo
    showToast(err.message, "error");
  }
}

// Función 'renderPredictionResult': pinta en la Página 2 el resultado completo devuelto por POST /api/predictions
function renderPredictionResult(res) {
  // Ocultamos el texto inicial y mostramos el panel de resultados
  $("predictionPlaceholder").classList.add("hidden");
  $("predictionResultBody").classList.remove("hidden");

  // Extraemos los 3 bloques de la respuesta: financieros, subsidio y predicción IA
  const { financials, subsidy, prediction } = res;
  // Convertimos la probabilidad (0..1) a porcentaje con 1 decimal
  const probPct = (prediction.probability_yes * 100).toFixed(1);
  const willBuy = prediction.predicted_will_buy === "Yes";

  // Pintamos nombre del modelo, veredicto en verde o rojo y ancho de la barra de probabilidad
  $("resModelName").textContent = prediction.model_name;
  $("resVerdict").textContent = willBuy ? "Comprará EV (Sí)" : "No comprará EV (No)";
  $("resVerdict").style.color = willBuy ? "var(--success)" : "var(--danger)";
  $("resProbPct").textContent = `${probPct}%`;
  $("resProbBar").style.width = `${probPct}%`;

  // Pintamos la insignia del subsidio calculado (ej. "Yes (5/5 pts · umbral 3)")
  const subBadge = $("resSubsidyBadge");
  subBadge.textContent = `${subsidy.subsidy_available} (${subsidy.score}/${subsidy.max_score} pts · umbral ${subsidy.threshold})`;
  subBadge.className = `badge ${subsidy.subsidy_available === "Yes" ? "badge-success" : "badge-danger"}`;

  // Generamos la tabla transparente criterio por criterio usando subsidy.breakdown
  $("resSubsidyBreakdown").innerHTML = subsidy.breakdown
    .map(
      (item) => `
      <tr>
        <td>${item.criterion}</td>
        <td>${item.detail}</td>
        <td><strong>${item.points}/${item.max_points}</strong></td>
      </tr>
    `
    )
    .join("");

  // Rellenamos el bloque financiero (renta en EUR, coste anual EV, coste anual gasolina y ahorro anual)
  $("resApiSources").textContent =
    `FX: ${financials.usd_eur_source} | Luz: ${financials.electricity_source}`;
  $("resIncomeEur").textContent = `${financials.annual_income_eur.toLocaleString("es-ES")} €`;
  $("resEvCost").textContent = `${financials.annual_ev_cost_eur.toLocaleString("es-ES")} €/año`;
  $("resGasCost").textContent = `${financials.annual_gas_cost_eur.toLocaleString("es-ES")} €/año`;
  $("resSavingsEur").textContent = `${financials.estimated_annual_savings_eur.toLocaleString("es-ES")} €/año`;
}

// Función asíncrona 'loadPredictionsHistory': consulta GET /api/predictions y rellena la tabla de historial
async function loadPredictionsHistory() {
  try {
    const data = await apiFetch("/api/predictions?limit=25");
    const tbody = $("predictionsTableBody");
    // Si aún no hay ninguna predicción guardada en SQLite, mostramos mensaje informativo
    if (!data.items.length) {
      tbody.innerHTML =
        '<tr><td colspan="8" class="muted">Todavía no hay predicciones registradas.</td></tr>';
      return;
    }

    // Construimos cada fila del historial con sus 3 botones de acción (Confirmar Sí, Confirmar No, Eliminar)
    tbody.innerHTML = data.items
      .map((item) => {
        const confirmed = item.confirmed_will_buy
          ? `<span class="badge ${item.confirmed_will_buy === "Yes" ? "badge-success" : "badge-danger"}">${item.confirmed_will_buy}</span>`
          : '<span class="badge">Pendiente</span>';
        return `
          <tr>
            <td>#${item.id}</td>
            <td>${item.employee_code}</td>
            <td><strong>${item.predicted_will_buy}</strong></td>
            <td>${(item.probability_yes * 100).toFixed(1)}%</td>
            <td>${item.calculated_subsidy}</td>
            <td>${item.estimated_annual_savings_eur} €</td>
            <td>${confirmed}</td>
            <td class="actions-cell">
              <button class="btn btn-sm btn-success" onclick="confirmPrediction(${item.id}, 'Yes')">Confirmar Sí</button>
              <button class="btn btn-sm btn-secondary" onclick="confirmPrediction(${item.id}, 'No')">Confirmar No</button>
              <button class="btn btn-sm btn-danger" onclick="deletePrediction(${item.id})">Eliminar</button>
            </td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Función global (en 'window' para que funcione desde onclick) que llama a PATCH /api/predictions/{id}/confirm
window.confirmPrediction = async (id, value) => {
  try {
    await apiFetch(`/api/predictions/${id}/confirm`, {
      method: "PATCH",
      body: JSON.stringify({ confirmed_will_buy: value }),
    });
    showToast(`Lead #${id} confirmado como '${value}' y guardado en SQLite.`, "success");
    // Refrescamos historial e insights para ver el nuevo lead contado en KPIs
    await Promise.all([loadPredictionsHistory(), loadInsightsAndMetrics()]);
  } catch (err) {
    showToast(err.message, "error");
  }
};

// Función global que llama a DELETE /api/predictions/{id} para eliminar un registro del historial
window.deletePrediction = async (id) => {
  try {
    await apiFetch(`/api/predictions/${id}`, { method: "DELETE" });
    showToast(`Predicción #${id} eliminada.`, "success");
    await Promise.all([loadPredictionsHistory(), loadInsightsAndMetrics()]);
  } catch (err) {
    showToast(err.message, "error");
  }
};

// Función asíncrona 'loadEmployees': consulta GET /api/employees y rellena el selector superior y la tabla RBAC
async function loadEmployees() {
  try {
    const data = await apiFetch("/api/employees");
    // Guardamos la lista de empleados en nuestro estado global
    state.employees = data.items;

    // Rellenamos el desplegable de usuario activo en la cabecera
    const select = $("employeeSelect");
    const current = state.activeEmployeeCode;
    select.innerHTML = state.employees
      .map(
        (e) =>
          `<option value="${e.employee_code}">${e.employee_code} · ${e.full_name} (${e.role})</option>`
      )
      .join("");

    // Mantenemos seleccionado el empleado actual si sigue existiendo; si no, seleccionamos el primero
    if (state.employees.some((e) => e.employee_code === current)) {
      select.value = current;
    } else if (state.employees.length) {
      state.activeEmployeeCode = state.employees[0].employee_code;
      select.value = state.activeEmployeeCode;
    }

    // Rellenamos la tabla editable de la Página 3 (Gestión de Permisos)
    const tbody = $("employeesTableBody");
    tbody.innerHTML = state.employees
      .map(
        (e) => `
        <tr data-code="${e.employee_code}">
          <td><strong>${e.employee_code}</strong></td>
          <td>${e.full_name}</td>
          <td>${e.department}</td>
          <td>${e.role}</td>
          <td><input type="checkbox" class="emp-use-model" ${e.can_use_model ? "checked" : ""} /></td>
          <td><input type="checkbox" class="emp-manage-perm" ${e.can_manage_permissions ? "checked" : ""} /></td>
          <td><input type="checkbox" class="emp-active" ${e.active ? "checked" : ""} /></td>
          <td class="actions-cell">
            <button class="btn btn-sm btn-primary" onclick="saveEmployee('${e.employee_code}', this)">Guardar</button>
            <button class="btn btn-sm btn-danger" onclick="removeEmployee('${e.employee_code}')">Eliminar</button>
          </td>
        </tr>
      `
      )
      .join("");

    // Actualizamos los permisos visuales tras recargar empleados
    updateRoleUI();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Función global que lee los 3 checkboxes de la fila y envía PUT /api/employees/{code}
window.saveEmployee = async (code, btnEl) => {
  // Localizamos la fila <tr> padre del botón 'Guardar' pulsado
  const row = btnEl.closest("tr");
  // Construimos el JSON con el estado booleano actual de las 3 casillas
  const payload = {
    can_use_model: row.querySelector(".emp-use-model").checked,
    can_manage_permissions: row.querySelector(".emp-manage-perm").checked,
    active: row.querySelector(".emp-active").checked,
  };
  try {
    await apiFetch(`/api/employees/${code}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    showToast(`Permisos actualizados para ${code}.`, "success");
    await loadEmployees();
  } catch (err) {
    showToast(err.message, "error");
  }
};

// Función global que envía DELETE /api/employees/{code} para dar de baja a un empleado
window.removeEmployee = async (code) => {
  try {
    await apiFetch(`/api/employees/${code}`, { method: "DELETE" });
    showToast(`Empleado ${code} eliminado.`, "success");
    await loadEmployees();
  } catch (err) {
    showToast(err.message, "error");
  }
};

// Función 'setupFormsAndEvents': registra todos los escuchadores de eventos (clics, cambios y envíos de formulario)
function setupFormsAndEvents() {
  // Al cambiar el empleado en el desplegable superior, actualizamos el estado y la interfaz RBAC
  $("employeeSelect").addEventListener("change", (e) => {
    state.activeEmployeeCode = e.target.value;
    updateRoleUI();
  });

  // Botones manuales de refresco en las 3 páginas
  $("refreshInsightsBtn").addEventListener("click", loadInsightsAndMetrics);
  $("refreshPredictionsBtn").addEventListener("click", loadPredictionsHistory);
  $("refreshEmployeesBtn").addEventListener("click", loadEmployees);

  // Envío del formulario de predicción (Página 2 -> POST /api/predictions)
  $("predictForm").addEventListener("submit", async (e) => {
    // Evitamos que el navegador recargue la página al enviar el formulario
    e.preventDefault();
    // Instanciamos FormData para leer los 12 campos del formulario por su atributo 'name'
    const fd = new FormData(e.target);
    // Convertimos los campos numéricos con Number() y montamos el objeto JSON exacto de DatosCliente
    const payload = {
      Age: Number(fd.get("Age")),
      Annual_Income_USD: Number(fd.get("Annual_Income_USD")),
      Daily_Commute_km: Number(fd.get("Daily_Commute_km")),
      Number_of_Cars_Owned: Number(fd.get("Number_of_Cars_Owned")),
      Charging_Stations_Near_Home: Number(fd.get("Charging_Stations_Near_Home")),
      Charging_Stations_Near_Work: Number(fd.get("Charging_Stations_Near_Work")),
      Environmental_Concern_Level: Number(fd.get("Environmental_Concern_Level")),
      Gender: fd.get("Gender"),
      City_Type: fd.get("City_Type"),
      Current_Car_Type: fd.get("Current_Car_Type"),
      Home_Charging_Possible: fd.get("Home_Charging_Possible"),
      Range_Anxiety_Level: fd.get("Range_Anxiety_Level"),
    };

    try {
      // Enviamos la petición POST a FastAPI y pintamos el resultado devuelto
      const res = await apiFetch("/api/predictions", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      renderPredictionResult(res);
      showToast(`Predicción #${res.prediction_id} completada.`, "success");
      await loadPredictionsHistory();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Clic en el botón de reentrenamiento bajo demanda (POST /api/model/retrain)
  $("retrainBtn").addEventListener("click", async () => {
    const btn = $("retrainBtn");
    // Desactivamos temporalmente el botón mientras el servidor reentrena los 3 modelos
    btn.disabled = true;
    btn.textContent = "Reentrenando...";
    try {
      const summary = await apiFetch("/api/model/retrain", { method: "POST" });
      showToast(`Modelo reentrenado: ${summary.best_model} (${summary.total_rows.toLocaleString("es-ES")} filas).`, "success");
      // Recargamos la tabla de métricas en la Página 1 con los nuevos resultados
      await loadInsightsAndMetrics();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      // Pase lo que pase, restauramos el texto y estado del botón
      btn.textContent = "Reentrenar modelo con datos confirmados";
      updateRoleUI();
    }
  });

  // Envío del formulario de alta de empleado (Página 3 -> POST /api/employees)
  $("createEmployeeForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    // Construimos el objeto JSON exacto que espera la clase EmpleadoNuevo en FastAPI
    const payload = {
      employee_code: String(fd.get("employee_code")).trim(),
      full_name: String(fd.get("full_name")).trim(),
      department: fd.get("department"),
      role: String(fd.get("role")).trim(),
      // Los checkboxes marcados devuelven "on" en FormData; convertimos a booleano True/False
      can_use_model: fd.get("can_use_model") === "on",
      can_manage_permissions: fd.get("can_manage_permissions") === "on",
      active: true,
    };

    try {
      await apiFetch("/api/employees", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showToast(`Empleado ${payload.employee_code.toUpperCase()} creado.`, "success");
      // Limpiamos el formulario tras crear el empleado
      e.target.reset();
      await loadEmployees();
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

// Punto de entrada al cargar la página: cuando el HTML está listo ('DOMContentLoaded'), inicializamos todo
document.addEventListener("DOMContentLoaded", async () => {
  setupNavigation();
  setupFormsAndEvents();
  // Cargamos en paralelo los empleados (selector RBAC) y los insights + métricas del modelo
  await Promise.all([loadEmployees(), loadInsightsAndMetrics()]);
});
