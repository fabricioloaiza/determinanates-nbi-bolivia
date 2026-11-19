# Determinantes geoespaciales del NBI municipal en Bolivia

Código, datos y resultados (extracción de variables y modelo econométrico espacial) de la tesis de licenciatura en Ingeniería Financiera (Universidad Católica Boliviana "San Pablo", Cochabamba):

> *Determinantes geoespaciales del Índice de Necesidades Básicas Insatisfechas municipal en Bolivia: un modelo de econometría espacial con datos del Censo 2024.*

Unidad de análisis: los 343 municipios y TIOC de Bolivia. Año de las variables satelitales: 2023. Clave de unión en todos los archivos: `codigo_ine` (6 dígitos; leer como texto para conservar el cero inicial).

La metodología toma como base el trabajo de Peñafiel (2026) para Ecuador ([repositorio original](https://github.com/Michaeljo112/Estimando-la-pobreza-parroquial)) y lo adapta y mejora para Bolivia. Ese código no se incluye aquí.

## Variables

| Variable | Fuente | Detalle |
|---|---|---|
| NBI (dependiente) | INE, Censo 2024, POBREZA.xlsx | % de personas pobres por NBI |
| Tasa de ocupación (TO) | INE, Censo 2024, Características económicas | ocupados / PET (14+ años) × 100 |
| Tasa de asalarización | INE, Censo 2024, Características económicas, Cuadro 4 | asalariados / ocupados con categoría × 100 |
| Luminosidad nocturna | `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG` | principal (desde el 19/11/2026): media de las 12 medias mensuales calculadas solo con píxeles con `cf_cvg` > 0 (log); robustez: la misma sin máscara (variable anterior), ponderada por `cf_cvg` y VNL V2.2 `average_masked` |
| NDVI y MNDWI | `COPERNICUS/S2_HARMONIZED` | escenas con <20 % de nubes, máscara Cloud Score+ (`cs_cdf` ≥ 0,60), media anual, 10 m |
| Cobertura construida | `ESA/WorldCover/v200` (2021, clase 50) | principal (log); robustez: `GOOGLE/DYNAMICWORLD/V1` 2023 (moda anual, clase 6) |
| MODIS urbano | `MODIS/061/MCD12Q1` (clase 13) | reemplazado: 112 municipios en cero y signo inestable |
| Altitud | `USGS/SRTMGL1_003` | media, desviación estándar y % del área sobre 3000 m |

Las decisiones y las cifras que las respaldan están en [`docs/estado_extraccion_gee.md`](docs/estado_extraccion_gee.md).

## Estructura

```
extraccion/        Scripts de Earth Engine y sus insumos (se ejecutan desde esta carpeta)
  extraccion_gee_2023.py          VIIRS, Sentinel-2, MODIS y cobertura construida
  extraccion_altitud_srtm.py      Altitud SRTM (reutiliza funciones del anterior)
  extraccion_viirs_cfcvg.py       VIIRS sin píxeles con cf_cvg = 0 (variable principal; reutiliza funciones del primero)
  municipios_bolivia_2024_detalle_shp.zip   Límites municipales (ver licencia abajo)
  tabla_municipios_ine.csv        Unión codigo_ine ↔ nombres del INE, con NBI 2024
preparacion/       Unión con el INE, derivados espaciales y selección de variables
  union_ine_limites.py, derivados_espaciales.py, simplificar_limites.py
  extraccion_asalarizacion.py     Tasa de asalarización desde el Cuadro 4 del INE
  viirs_principal_cfcvg.py        Pone en la base el VIIRS con máscara cf_cvg > 0 (variable principal)
  seleccion_variables/            Análisis que respaldan la elección de VIIRS y de la cobertura construida
pruebas/           Pruebas del script de extracción con un Earth Engine simulado, y comparar_salidas.py (compara dos corridas completas)
datos/
  ine/             POBREZA.xlsx y la base del INE de 343 municipios
  resultados/      CSV finales por fuente, base unida, procedencia.json y control de calidad
  espaciales/      Centroides, vecinos tipo reina y límites simplificados (solo para mapas)
  diagnostico/     Diagnóstico del fallo de Coripata (escenas y bisección)
modelo/            Estimación por etapas (00 a 10) y correr_todo.sh
docs/              Estado de la extracción y del modelo, pendientes de la tesis, notas del INE y hallazgos de Peñafiel
```

## Modelo

Especificación aprobada: modelo de error espacial (SEM) estimado por GMM robusto a heterocedasticidad (`spreg.GM_Error_Het`), matriz k-NN con k = 5 (AIC mínimo), estandarizada por filas, n = 343:

NBI = β₀ + β₁ ln VIIRS + β₂ NDVI + β₃ MNDWI + β₄ TO + β₅ ln WorldCover + u,  u = λWu + ε

| Script | Etapa | Salidas |
|---|---|---|
| `00_verificar_datos.py` | Integridad de la base y cifras documentadas | consola |
| `01_descriptivos_mapas.py` | Descriptivos y mapas | `etapa1_tablas.xlsx`, fig1–fig4 |
| `02_moran_lisa.py` | I de Moran (k = 2 a 15) y LISA con FDR (k = 6) | `etapa2_tablas.xlsx`, fig5–fig8 |
| `03_mco_lm.py` | MCO (HC1), diagnósticos y pruebas LM | `etapa3_tablas.xlsx`, fig9–fig14 |
| `04_modelo_sem.py` | SEM para k = 2 a 15 y elección de k (el AIC del SEM cuenta λ) | `etapa4_tablas.xlsx`, fig15–fig19 |
| `05_robustez.py` | 12 pruebas de robustez (R1–R7) | `etapa5_tablas.xlsx`, fig20 |
| `06_hipotesis.py` | Contraste de hipótesis | `etapa6_tablas.xlsx`, fig21 |
| `07_robustez_asalarizacion.py` | Tasa de asalarización en lugar de la TO | `etapa7_tablas.xlsx`, fig22 |
| `08_cifras_complementarias.py` | Cifras citadas fuera de las tablas | `cifras_complementarias.xlsx` |
| `09_supuestos_distribucion.py` | Normalidad de residuos y NBI en logit | `supuestos_distribucion.xlsx` |
| `10_modelo_solo_satelital.py` | SEM solo con variables satelitales (sin la TO) | `etapa10_tablas.xlsx` |
| `11_sem_gmm_homocedastico.py` | SEM con GMM homocedástico frente al principal, k = 2 a 15 | `etapa11_tablas.xlsx` |
| `12_lisa_k5.py` | LISA con la matriz del modelo final (k = 5) y comparación con k = 6 | `etapa12_tablas.xlsx`, `fig_lisa_fdr_k5.png` |
| `13_hausman_espacial.py` | Prueba de Hausman espacial (Pace y LeSage, 2008), MCO frente a SEM por ML, k = 2 a 15 | `etapa13_tablas.xlsx` |
| `14_sdem.py` | Modelo Durbin espacial del error (SDEM): efectos directos, indirectos y totales, k = 2 a 15 | `etapa14_tablas.xlsx` |
| `15_densidad.py` | Densidad de población del censo en lugar de la cobertura construida y junto a ella, k = 2 a 15 | `etapa15_tablas.xlsx` |
| `16_viirs_cfcvg.py` | Modelo principal (VIIRS con cf_cvg > 0) frente al VIIRS sin máscara (anterior) y al ponderado por cf_cvg, k = 2 a 15; requiere `datos/resultados/viirs_cfcvg_2023.csv` | `etapa16_tablas.xlsx` |

```bash
pip install -r requirements.txt
bash modelo/correr_todo.sh salidas_modelo   # desde la raíz; ~1 minuto
```

Probado con Python 3.13, libpysal 4.15.1, esda 2.10.0, spreg 1.9.2, mapclassify 2.11.0, statsmodels 0.15.0 y geopandas 1.2.0. Con esas versiones y la semilla fija (20261113) se reproducen las cifras de [`docs/estado_modelo.md`](docs/estado_modelo.md). La única diferencia que marca `cifras_complementarias.xlsx` (VIF de NDVI 1,20 frente a 2,5) es un error ya corregido del registro, no del cálculo. Ante cualquier diferencia entre ese documento y una tabla, vale la tabla.

## Cómo reproducir la extracción

Requiere una cuenta de Google Earth Engine con un proyecto de Cloud registrado para uso no comercial.

```bash
pip install -r requirements.txt
earthengine authenticate
cd extraccion
python extraccion_gee_2023.py validar
python extraccion_gee_2023.py conexion --proyecto TU_PROYECTO
python extraccion_gee_2023.py completo --escala-s2 10 --confirmar --proyecto TU_PROYECTO
python extraccion_gee_2023.py completo --variables construido --confirmar --proyecto TU_PROYECTO
python extraccion_gee_2023.py estado --esperar --proyecto TU_PROYECTO
python extraccion_gee_2023.py descargar --escala-s2 10 --proyecto TU_PROYECTO
python extraccion_altitud_srtm.py completo --confirmar --proyecto TU_PROYECTO
python extraccion_viirs_cfcvg.py completo --confirmar --proyecto TU_PROYECTO   # variable principal de VIIRS
python extraccion_viirs_cfcvg.py descargar --proyecto TU_PROYECTO
```

La variable principal de luminosidad nocturna no sale de `extraccion_gee_2023.py` (que promedia sin enmascarar `cf_cvg` y se conserva sin cambios), sino de `extraccion_viirs_cfcvg.py` más la preparación:

```bash
python preparacion/viirs_principal_cfcvg.py datos/resultados/base_analisis_343.csv datos/resultados/viirs_cfcvg_2023.csv datos/resultados/base_analisis_343.csv
```

(se aplica una sola vez; la base del repositorio ya la tiene aplicada y guarda la variable anterior en `viirs_media_anual_sin_mascara`).

Los cálculos se hacen en Earth Engine con tareas por lotes que guardan tablas en los assets del proyecto; `descargar` las une y escribe `salidas/`. `procedencia.json` registra colecciones, filtros, escalas, versión de la librería y tareas de cada corrida.

Notas para reproducir exactamente:

- Todos los resultados se calcularon con `tileScale` 4. En `procedencia.json`, los registros anteriores al 10/11/2026 23:09 UTC listan el plan completo, no solo las tareas enviadas; el registro con `tileScale` 8 corresponde a un reenvío fallido de Coripata que no produjo resultados.
- Las geometrías se envían redondeadas a 6 decimales, salvo cuando el redondeo las vuelve inválidas. Solo Coripata (021402) se calculó con el polígono original; en Coroico la diferencia medida fue del orden de 10⁻⁸.
- El archivo `CARACTERÍSTICAS ECONÓMICAS.xlsx` del INE (62 MB) no se incluye por tamaño; se descarga de [cpv2024.ine.gob.bo](https://cpv2024.ine.gob.bo) (tabulados por municipio).

## Fuentes y licencias

- Límites municipales: Lab TecnoSocial (2026), *Unidades territoriales del nivel municipal de Bolivia 2024 (CPV-2024)*, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), uso referencial (no define jurisdicciones). [Sitio del conjunto de datos](https://lab-tecnosocial.github.io/municipios-bolivia-2024/).
- Censo 2024: Instituto Nacional de Estadística de Bolivia.
- Imágenes y productos satelitales: catálogo de Google Earth Engine (NOAA, ESA/Copernicus, Google, NASA/USGS), según los términos de cada conjunto de datos.
