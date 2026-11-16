# Código de Peñafiel (2026): qué hace realmente

Fuente: repositorio GitHub Michaeljo112/Estimando-la-pobreza-parroquial (zip completo revisado el 23/10/2026, incluido en esta carpeta). Todo en Python (cuadernos Jupyter).

## Modelo (modelSEMKNNN_def.ipynb)
- Librerías: pandas, geopandas, statsmodels, scikit-learn, libpysal, esda, spreg.
- NBI = Pobres / Personas (base personas, no hogares).
- Muestra de 123 parroquias: se eliminan las que tienen cero en área urbana MODIS, edificaciones, escuelas o densidad de servicios (necesario para aplicar logaritmos).
- Selección de variables: 7 métodos (adelante, atrás, Lasso/ElasticNet, RFE, random forest, SelectKBest, Boruta); el modelo final usa el conjunto de RFE: log_ct, log_viirs, ndvi, mndwi, er.
- MCO con errores robustos HC1 como modelo base.
- I de Moran sobre los residuos de MCO con matriz de contigüidad tipo reina (Queen), no con k-NN.
- No hay pruebas del multiplicador de Lagrange: pasa directo al SEM.
- Matriz k-NN: libpysal KNN.from_dataframe (centroides), estandarizada por filas (transform = 'r').
- Elección de k: bucle k = 2…15 estimando GM_Error (spreg) con las 5 variables finales y eligiendo el k que maximiza pr2 (pseudo R² de spreg). Resultado k = 3.
- Estimador final: spreg.GM_Error (SEM por GMM, Kelejian-Prucha).

## Discrepancia importante: tasa de empleo (er)
- El paper la define como "percentage of employed persons within the labor force" (ocupados / PEA).
- El código calcula er = Ocupada / Fuera de la fuerza de trabajo (media 1,31: no es un porcentaje).
- Los coeficientes publicados (er = −0,2756) salen del cálculo del código, no de la definición del paper.
- Implicación para la tesis: no comparar magnitudes de coeficientes. La TO de la tesis usa ocupados / PET (decisión del 23/10/2026).

## Extracción satelital
- NDVI y MNDWI: Sentinel-2 (COPERNICUS/S2_HARMONIZED), filtro de nubes < 20 %, media anual, reducción por media zonal a 10 m. NDVI = B8/B4; MNDWI = B3/B11.
- VIIRS: colección "Stray Light Corrected Nighttime Day/Night Band Composites Version 1" (mensual); variable avg_rad_max = máximo anual de la radiancia promedio; en el modelo se usa log(viirs). No hay cuaderno de VIIRS en el repositorio.
- MODIS: MCD12Q1 (colección 006 en el paper; hoy está vigente la 061). Área urbana ocupada / área total. No hay cuaderno en el repositorio.
- Año de las variables: 2022 (año del censo ecuatoriano).
