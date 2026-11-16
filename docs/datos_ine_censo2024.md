# Datos del INE, Censo 2024 (tabulados por municipio)

Fuente: TABULADOS_POR_MUNICIPIO.zip del portal cpv2024.ine.gob.bo (revisado el 26/10/2026). Base limpia generada: Base_INE_Censo2024_343_municipios.xlsx (NBI y Tasa de Ocupación con fórmulas).

## NBI
- Archivo POBREZA.xlsx, Cuadro 1 (número) y Cuadro 2 (porcentaje), años 2012 y 2024, por municipio/TIOC y área.
- Base personas. Incidencia = población pobre / población de referencia para el NBI × 100 (ficha técnica del INE).
- Población de referencia: excluye viviendas colectivas, residentes en el exterior, personas en tránsito y quienes no informaron alguna variable del cálculo.
- Clasificación en 5 niveles: necesidades básicas satisfechas y umbral (no pobres); pobreza moderada, indigencia y marginalidad (pobres). No es la regla de "al menos una carencia".
- Componentes: vivienda (materiales, espacios), servicios e insumos (agua y saneamiento, energía), educación, salud.
- 343 municipios/TIOC. NBI 2024 municipal: media 51,2 %, desviación 20,4, rango 7,0–94,6.

## Empleo
- Archivo CARACTERÍSTICAS ECONÓMICAS.xlsx, Cuadro 1 (condición de actividad, número) y Cuadro 3 (indicadores: TBP, TGP, TOP, ICE, TO).
- PET = 14 o más años (Ley 548). Tasa de ocupación del INE = ocupados / (PEA + inactivos) × 100; excluye "sin especificar". Reproducida exactamente.
- TO 2024 municipal: media 75,9 %, desviación 6,2. Ocupados/PEA tendría desviación de solo 0,95 (casi constante): por eso se usa PET.
- Correlación NBI–TO = +0,63 (positiva). Con control por % de población urbana, el coeficiente de TO sigue positivo y significativo. La hipótesis H1 de signo negativo probablemente no se cumpla; mecanismo plausible: en municipios rurales la ocupación incluye agricultura de subsistencia y trabajo familiar no remunerado.

## Unión de tablas
- Los tabulados no traen código municipal: unir por departamento, provincia y nombre normalizado.
- POBREZA.xlsx escribe "TIOCa" en dos TIOC (Raqaypampa y Jatun Ayllu Yura); corregir a "TIOC-".
