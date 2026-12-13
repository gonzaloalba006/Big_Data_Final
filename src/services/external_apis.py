import requests

URL_CAMBIO_DIVISA = "https://api.frankfurter.dev/v1/latest?from=USD&to=EUR"
URL_PRECIO_LUZ = "https://preciotarifaluz.es/datos/precios.json"
CAMBIO_RESPALDO = 0.92
PRECIO_LUZ_RESPALDO = 0.15

DIAS_USO_ANIO = 300
CONSUMO_EV_KWH_KM = 0.17
CONSUMO_GAS_L_KM = 0.068
PRECIO_GASOLINA_EUR_L = 1.60


def obtener_tipo_cambio_usd_eur():
    """Consulta el cambio USD -> EUR usando requests.get()."""
    try:
        # Llamamos a 'requests.get()' pasando la URL y un límite máximo de espera de 5 segundos (timeout=5)
        r = requests.get(URL_CAMBIO_DIVISA, timeout=5)
        if r.status_code == 200:

            datos = r.json()
            # Redondeamos a 4 decimales
            cambio = round(float(datos["rates"]["EUR"]), 4)
            return {
                "rate": cambio,
                "source": "live",
                "provider": "Frankfurter API",
            }
    except Exception:
        pass
    # Si la petición falló o no devolvió 200, retornamos el diccionario con el valor de respaldo y source="fallback"
    return {
        "rate": CAMBIO_RESPALDO,
        "source": "fallback",
        "provider": "Frankfurter API",
    }


def obtener_precio_luz_kwh():
    """Consulta el precio medio diario de la electricidad en España (€/kWh)."""
    try:

        r = requests.get(URL_PRECIO_LUZ, timeout=5)

        if r.status_code == 200:

            datos = r.json()

            # Usamos el método '.get("dias", {})' para leer la clave "dias" de forma segura
            dias = datos.get("dias", {})
            # Obtenemos las claves (fechas en formato AAAA-MM-DD), las ordenamos con 'sorted()' y tomamos la última [-1]
            ultimo_dia = sorted(dias.keys())[-1]
            # Leemos el campo "media" (precio medio en €/kWh), lo convertimos a decimal con 'float()' y redondeamos a 4 decimales
            precio_medio = round(float(dias[ultimo_dia]["media"]), 4)

            return {
                "price_eur_kwh": precio_medio,
                "source": "live",
                "provider": "preciotarifaluz.es (Red Eléctrica)",
            }
    except Exception:
        pass
    # Si no se pudo consultar la API externa, devolvemos el valor de respaldo seguro (0.15 €/kWh)
    return {
        "price_eur_kwh": PRECIO_LUZ_RESPALDO,
        "source": "fallback",
        "provider": "preciotarifaluz.es (Red Eléctrica)",
    }


def enriquecer_datos_financieros(ingresos_usd, km_diarios):
    """Convierte ingresos a EUR y calcula el ahorro anual EV vs gasolina."""

    cambio_info = obtener_tipo_cambio_usd_eur()
    luz_info = obtener_precio_luz_kwh()

    tipo_cambio = cambio_info["rate"]
    precio_kwh = luz_info["price_eur_kwh"]

    ingresos_eur = round(ingresos_usd * tipo_cambio, 2)

    coste_diario_ev = round(km_diarios * CONSUMO_EV_KWH_KM * precio_kwh, 2)

    coste_diario_gas = round(km_diarios * CONSUMO_GAS_L_KM * PRECIO_GASOLINA_EUR_L, 2)

    coste_anual_ev = round(coste_diario_ev * DIAS_USO_ANIO, 2)

    coste_anual_gas = round(coste_diario_gas * DIAS_USO_ANIO, 2)

    ahorro_anual = round(coste_anual_gas - coste_anual_ev, 2)

    return {
        "annual_income_usd": round(ingresos_usd, 2),
        "annual_income_eur": ingresos_eur,

        "daily_commute_km": round(km_diarios, 2),

        "exchange_rate_usd_eur": tipo_cambio,
        "usd_eur_source": cambio_info["source"],

        "electricity_price_eur_kwh": precio_kwh,
        "electricity_source": luz_info["source"],

        "daily_ev_cost_eur": coste_diario_ev,
        "daily_gas_cost_eur": coste_diario_gas,

        "annual_ev_cost_eur": coste_anual_ev,
        "annual_gas_cost_eur": coste_anual_gas,

        "estimated_annual_savings_eur": ahorro_anual,
    }
