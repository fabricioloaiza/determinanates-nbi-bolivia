# Estado de la extracción satelital 2023 (Earth Engine)

Actualizado: 10/11/2026. **Extracción completa: 343 municipios en las tres fuentes.**
Datos finales: `datos_gee/viirs_2023.csv`, `datos_gee/sentinel2_2023_e010.csv`, `datos_gee/modis_2023.csv` y `datos_gee/procedencia.json`. Clave de unión: `codigo_ine` (6 dígitos, leer como texto). Script: `referencia/extraccion_gee_2023.py`. Tabla de unión con el INE: `referencia/tabla_municipios_ine.csv`.

## Cuenta y proyecto
- Earth Engine con Gmail personal. Proyecto Cloud `panchogeta777`, uso no comercial, nivel Comunidad (150 EECU-h/mes, sin facturación). Consumo total de la extracción: ~0,27 EECU-h.

## Límites municipales
- Lab TecnoSocial (2026), *Unidades territoriales del nivel municipal de Bolivia 2024 (CPV-2024)*, CC BY 4.0, uso referencial. Versión detallada.
- 343 unidades con `codigo_ine`; las 343 coinciden con POBREZA.xlsx (unión por departamento, provincia y nombre normalizado).

## Método aplicado
- Año 2023 completo (incluye el 31 de diciembre).
- Sentinel-2: `COPERNICUS/S2_HARMONIZED` (TOA, como Peñafiel), escenas con menos de 20 % de nubes, máscara Cloud Score+ (`cs_cdf` >= 0,60) antes de promediar (cambio deliberado frente a Peñafiel), media anual de NDVI y MNDWI, escala 10 m, `tileScale` 4.
- VIIRS: mensual `VCMSLCFG`; variables `viirs_avg_rad_max` (máximo anual por píxel, media zonal), `viirs_media_anual`, `viirs_max_mensual_zonal`; además `viirs_anual_masked` de VNL V2.2 (`NOAA/VIIRS/DNB/ANNUAL_V22`, `average_masked`, sin incendios ni fondo; citar Elvidge et al., 2021).
- MODIS: MCD12Q1 061, clase urbana 13; `modis_auo` = área urbana / área válida.
- Geometrías: redondeadas a 6 decimales salvo cuando el redondeo las vuelve inválidas. Solo Coripata (021402) se calculó con el polígono original. En Coroico, la diferencia entre ambos polígonos fue del orden de 10⁻⁸ en NDVI y MNDWI.
- Todos los resultados usan `tileScale` 4. En `procedencia.json`, los registros anteriores al 10/11/2026 23:09 UTC listan el plan completo y no solo las tareas enviadas; el registro con `tileScale` 8 (10/11 03:24 UTC) corresponde a un reenvío fallido de Coripata y no produjo resultados.

## Hallazgos de la revisión de datos
- VIIRS: `viirs_avg_rad_max` correlaciona positivamente con NDVI (Spearman 0,30) y `viirs_media_anual` no (-0,05): consistente con incendios que inflan el máximo en tierras bajas con vegetación. `viirs_anual_masked` < 0,05 en 207 de 343 municipios y 0 en Puerto Siles e Ingavi. `viirs_media_anual` no tiene ceros (mín. 0,19) y correlaciona 0,84 con la versión enmascarada: candidata a variable principal.
- MODIS: 112 de 343 municipios con 0 % urbano. Filtrar ceros o usar logaritmos, como Peñafiel, eliminaría un tercio de la muestra.
- MNDWI: valores más altos en municipios con salares (Uru Chipaya, Tahua, Esmeralda, Cruz de Machacamarca, Yunguyo del Litoral, Sabaya); la costra salina se confunde con agua.
- Observaciones despejadas: 8 municipios con menos de 15 por píxel, sobre todo en los Yungas (Caranavi 8,5; Alto Beni 9,1; Coroico 9,7; Coripata 12,6).

## Decisiones del 11/11/2026
- VIIRS: principal `viirs_media_anual` en logaritmo (B); robustez `viirs_anual_masked` en asinh (D); `viirs_avg_rad_max` en logaritmo (A) solo como comparación con Peñafiel. Justificación: el máximo anual por píxel está contaminado por incendios (Spearman con NDVI +0,29; razón máximo/media 1,53 en el tercil de NDVI bajo y 1,94 en el alto).
- MODIS se reemplaza: con MODIS el signo del coeficiente dependía de la transformación (nivel +0,88, t 3,7; logaritmo −1,56 a −2,11; asinh no significativo) y sus 112 ceros son probablemente error de medición a 500 m. Eliminar ceros sesgaba la muestra (NBI 60 frente a 47) y rompía la matriz de vecinos.
- Reemplazo: ESA WorldCover v200 (2021, 10 m, clase 50 Built-up; Zanaga et al., 2022) como principal; Dynamic World V1 2023 (moda anual de label, clase 6 built; Brown et al., 2022) como robustez. Variable: % del área clasificada del municipio. Pendiente: consultar con el docente el ajuste de H4 y del apartado 2.2.5.

- Criterio general (11/11/2026): Peñafiel (2026) es la base metodológica, no un modelo a replicar; se adapta y mejora para Bolivia. Las comparaciones con sus variables (VIIRS A, MODIS) son secundarias. MODIS queda solo como evidencia de por qué se reemplazó (tabla de inestabilidad del signo), no como modelo de comparación obligatorio.

## Cobertura construida extraída (12/11/2026)
- `claude/datos_gee/construido_2023.csv`: 149 tareas sin fallos, 343 municipios, sin nulos ni ceros. `wc_pct` (WorldCover 2021) media 0,97 %, rango 0,0008–39,3; `dw_pct` (Dynamic World 2023) media 1,97 %, rango 0,005–74,3.
- Base unida para el modelo: `claude/datos_gee/base_analisis_343.csv` (NBI, TO, VIIRS, Sentinel-2, MODIS y construido por `codigo_ine`).
- WC y DW ordenan casi igual (Spearman 0,92), pero DW da el doble de área en promedio; la razón DW/WC es mayor en Pando (4,6) y en los Yungas de La Paz, zonas nubladas con pocas observaciones de DW (3 municipios con menos de 5 por píxel; en 45 el área válida de DW es menor al 99 % de la de WC). Refuerza WorldCover como principal.
- Salares: valores de construido muy bajos (0,004–0,17 %); no hay contaminación por costra salina.
- Forma funcional (MCO de referencia: NBI ~ log VIIRS B + NDVI + MNDWI + TO + construido, HC1): en nivel, WC da coeficiente positivo (+1,49, t 6,3) que depende de los municipios más urbanos (sin los 10 más urbanos: t 0,95); en logaritmo es negativo y estable (−6,51, t −8,6; sin los 10 más urbanos −5,94, t −7,4). Asimetría de WC: 7,98 en nivel y 0,17 en logaritmo. DW en log: −5,45 (t −6,9).
- Hallazgo: log VIIRS y log WC miden casi la misma dimensión (Spearman 0,77). Con log WC en el modelo, VIIRS pierde efecto (coef −0,56, t −0,34; correlación parcial con NBI −0,02); sin los 5–10 municipios más urbanos, VIIRS recupera algo (t ≈ −2). Afecta a la hipótesis de VIIRS.
- Observación influyente en el modelo en log: Uru Chipaya (distancia de Cook 0,11; municipio de salar con NBI 67 %).

## Decisiones del 12/11/2026
- Cobertura construida: log(`wc_pct`) como variable principal (WorldCover 2021); log(`dw_pct`) como robustez. Justificación: asimetría 7,98 en nivel frente a 0,17 en log, y el resultado en nivel depende de pocas ciudades grandes.
- Se mantienen VIIRS y cobertura construida juntos, según las hipótesis originales. Si VIIRS no resulta significativo en el modelo espacial, se conserva H0 y se explica (ambas miden urbanización; Spearman 0,77).
- Extracción de datos terminada. Earth Engine solo se volvería a usar si aparece una variable nueva.

## Archivos espaciales para el modelo (claude/datos_gee/)
- `centroides_municipios.csv`: centroide de cada municipio en lon/lat y en metros en una proyección azimutal equidistante centrada en Bolivia (`+proj=aeqd +lat_0=-16.5 +lon_0=-64.5`). Usar `x_aeqd_m` y `y_aeqd_m` para la matriz k-NN (distancias en metros, no en grados).
- `vecinos_reina.csv`: lista de vecinos por contigüidad tipo reina calculada con los límites detallados. Tiene 1 isla: Coipasa (040902), sin vecinos; la matriz reina necesita tratarla (por ejemplo, asignarle su vecino más cercano) o documentarla. La k-NN no tiene ese problema.
- `municipios_simplificado.geojson`: límites simplificados (tolerancia 700 m) solo para mapas; no usarlo para calcular vecinos.

## Etapas que faltan
1. Descriptivos: tabla de estadísticas de todas las variables y mapas del NBI y de las variables explicativas.
2. Autocorrelación espacial del NBI: I de Moran global (permutaciones) y LISA con corrección FDR.
3. MCO con errores HC1: VIF, normalidad, heterocedasticidad, pruebas LM-lag y LM-error (y sus versiones robustas) para elegir entre SEM y SAR.
4. Modelo espacial elegido con k-NN: sensibilidad de k = 2 a 15 (pseudo-R² y AIC), I de Moran de los residuos.
5. Robustez (anexo): Dynamic World en lugar de WorldCover, VIIRS enmascarado (D), matriz tipo reina, sin Uru Chipaya.
6. Comprobación de hipótesis (4.2) y análisis de resultados (4.1).
7. Redacción: Capítulo III (incluida la extracción en Earth Engine como prueba piloto y procedimiento), Capítulo IV (4.1, 4.2, 4.3 con el Mapa de NBI 2024 y el PDES), conclusiones, recomendaciones, anexos con el código.
8. Con el docente: cambio de H4 (MODIS a cobertura construida) y reescritura del 2.2.5; nuevas referencias por verificar (Zanaga et al., 2022; Brown et al., 2022; Elvidge et al., 2021; Cloud Score+).
2. Modelo: MCO, pruebas LM-lag y LM-error, SEM con k-NN (k de 2 a 15 por pseudo-R², como Peñafiel), I de Moran de residuos; prueba con matriz tipo reina en anexo.
