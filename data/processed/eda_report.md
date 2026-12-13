# Informe EDA — Comprensión de los Datos (CRISP-DM)

- **Filas totales:** 668,665
- **Columnas totales:** 18
- **Nulos totales:** 0

## Distribución de Will_Buy_EV
```text
Will_Buy_EV
No     551886
Yes    116779
```

## Estadísticas numéricas (escala original)
```text
             Age  Annual_Income_USD  Daily_Commute_km  Number_of_Cars_Owned  Charging_Stations_Near_Home  Charging_Stations_Near_Work  Environmental_Concern_Level
count  668665.00          668665.00         668665.00             668665.00                    668665.00                    668665.00                    668665.00
mean       47.04          847692.67            321.58                  1.71                         4.96                         7.18                        29.35
std        12.88          286480.29            187.30                  0.73                         3.93                         5.19                        14.29
min        25.00          300000.00             50.00                  1.00                         0.00                         0.00                        10.00
25%        36.00          673760.00            172.00                  1.00                         2.00                         3.00                        20.00
50%        47.00          848800.00            336.00                  2.00                         4.00                         6.00                        30.00
75%        58.00         1027530.00            474.00                  2.00                         7.00                        10.00                        40.00
max        69.00         1885490.00            987.00                  4.00                        14.00                        19.00                        50.00
```

## Correlación con Will_Buy_EV y Subsidy_Available
```text
                             compra_bin  subsidio_bin
Age                             -0.0074       -0.0028
Annual_Income_USD                0.2257        0.0500
Daily_Commute_km                -0.0459       -0.0176
Number_of_Cars_Owned             0.0039        0.0008
Charging_Stations_Near_Home     -0.0164       -0.0161
Charging_Stations_Near_Work     -0.0122       -0.0141
Environmental_Concern_Level      0.4641        0.0840
subsidio_bin                     0.3424        1.0000
compra_bin                       1.0000        0.3424
```