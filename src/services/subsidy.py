
UMBRAL_SUBSIDIO = 3
PUNTUACION_MAXIMA = 5


def evaluar_subsidio(ingresos_eur, km_diarios, num_coches, tipo_ciudad, carga_en_casa):
    puntos = 0
    desglose = []

    # --- CRITERIO 1: Renta anual en euros (vale hasta 2 puntos) ---
    # Si la renta anual es menor o igual a 75.000 €, otorga 2 puntos, si es menor o igual a 95.000 €, otorga 1 punto, y si es superior a 95.000 €, no otorga puntos
    if ingresos_eur <= 75000:
        pts_renta = 2
        # ',.0f' formatea miles sin decimales
        detalle_renta = f"Renta {ingresos_eur:,.0f} € <= 75.000 € (+2 pts)"

    elif ingresos_eur <= 95000:
        pts_renta = 1
        detalle_renta = f"Renta {ingresos_eur:,.0f} € entre 75.001 € y 95.000 € (+1 pt)"

    else:
        pts_renta = 0
        detalle_renta = f"Renta {ingresos_eur:,.0f} € > 95.000 € (0 pts)"

    puntos = puntos + pts_renta
    desglose.append({
        "criterion": "Renta anual en EUR",
        # Booleano (True/False): indica si el cliente sumó algún punto en este criterio
        "met": pts_renta > 0,
        "points": pts_renta,
        "max_points": 2,
        "detail": detalle_renta,
    })

    # --- CRITERIO 2: Recorrido diario compatible con autonomía EV (vale 1 punto) ---
    # Evaluamos si el trayecto diario es menor o igual a 50 km
    if km_diarios <= 50:
        pts_km = 1
        # Formateamos con '.1f' (1 decimal)
        detalle_km = f"{km_diarios:.1f} km/día <= 50 km/día (+1 pt)"

    else:
        pts_km = 0
        detalle_km = f"{km_diarios:.1f} km/día > 50 km/día (0 pts)"

    puntos = puntos + pts_km
    desglose.append({
        "criterion": "Recorrido diario compatible",
        "met": pts_km == 1,
        "points": pts_km,
        "max_points": 1,
        "detail": detalle_km,
    })

    # --- CRITERIO 3: Vehículo único en el hogar (vale 1 punto) ---
    # Comprobamos si el cliente solo tiene 1 coche actualmente
    if num_coches == 1:
        pts_coches = 1
        detalle_coches = "1 vehículo en propiedad (+1 pt)"
    else:
        pts_coches = 0
        detalle_coches = f"{num_coches} vehículos en propiedad (0 pts)"

    puntos = puntos + pts_coches
    desglose.append({
        "criterion": "Vehículo único en el hogar",
        "met": pts_coches == 1,
        "points": pts_coches,
        "max_points": 1,
        "detail": detalle_coches,
    })

    # --- CRITERIO 4: Entorno rural o recarga doméstica posible (vale 1 punto) ---
    # Usamos el operador lógico 'or': basta con que se cumpla al menos una de las dos condiciones
    if tipo_ciudad == "Rural" or carga_en_casa == "Yes":
        pts_infra = 1
        detalle_infra = f"Zona {tipo_ciudad} / Recarga en casa: {carga_en_casa} (+1 pt)"
    else:
        # No cumple: 0 puntos
        pts_infra = 0
        # Texto explicativo
        detalle_infra = f"Zona {tipo_ciudad} sin recarga en casa (0 pts)"

    puntos = puntos + pts_infra
    desglose.append({
        "criterion": "Entorno rural o recarga en domicilio",
        "met": pts_infra == 1,
        "points": pts_infra,
        "max_points": 1,
        "detail": detalle_infra,
    })

    # --- DECISIÓN FINAL SEGÚN EL UMBRAL ---
    # Si la suma total alcanza o supera UMBRAL_SUBSIDIO (3 puntos), el cliente obtiene subsidio
    if puntos >= UMBRAL_SUBSIDIO:
        resultado = "Yes"
    else:
        resultado = "No"

    return {
        "subsidy_available": resultado,
        "score": puntos,
        "max_score": PUNTUACION_MAXIMA,
        "threshold": UMBRAL_SUBSIDIO,
        "breakdown": desglose,
    }
