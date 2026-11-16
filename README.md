# Determinantes geoespaciales del NBI municipal en Bolivia: extracción de datos

Código, datos y resultados de la extracción de variables para la tesis de licenciatura en Ingeniería Financiera (Universidad Católica Boliviana "San Pablo", Cochabamba):

> *Determinantes geoespaciales del Índice de Necesidades Básicas Insatisfechas municipal en Bolivia: un modelo de econometría espacial con datos del Censo 2024.*

Unidad de análisis: los 343 municipios y TIOC de Bolivia. Año de las variables satelitales: 2023. Clave de unión en todos los archivos: `codigo_ine` (6 dígitos; leer como texto para conservar el cero inicial).

La metodología toma como base el trabajo de Peñafiel (2026) para Ecuador ([repositorio original](https://github.com/Michaeljo112/Estimando-la-pobreza-parroquial)) y lo adapta y mejora para Bolivia. Ese código no se incluye aquí.

## Variables

| Variable | Fuente | Detalle |
|---|---|---|
| NBI (dependiente) | INE, Censo 2024, POBREZA.xlsx | % de personas pobres por NBI |
| Tasa de ocupación (TO) | INE, Censo 2024, Características económicas | ocupados / PET (14+ años) × 100 |
| Tasa de asalarización | INE, Censo 2024, Características económicas, Cuadro 4 | asalariados / ocupados con categoría × 100 |
| Luminosidad nocturna | `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG` | principal: media de las 12 medias mensuales (log); robustez: VNL V2.2 `average_masked` |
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
  municipios_bolivia_2024_detalle_shp.zip   Límites municipales (ver licencia abajo)
  tabla_municipios_ine.csv        Unión codigo_ine ↔ nombres del INE, con NBI 2024
preparacion/       Unión con el INE, derivados espaciales y selección de variables
  union_ine_limites.py, derivados_espaciales.py, simplificar_limites.py
  extraccion_asalarizacion.py     Tasa de asalarización desde el Cuadro 4 del INE
  seleccion_variables/            Análisis que respaldan la elección de VIIRS y de la cobertura construida
pruebas/           Pruebas del script de extracción con un Earth Engine simulado
datos/
  ine/             POBREZA.xlsx y la base del INE de 343 municipios
  resultados/      CSV finales por fuente, base unida, procedencia.json y control de calidad
  espaciales/      Centroides, vecinos tipo reina y límites simplificados (solo para mapas)
  diagnostico/     Diagnóstico del fallo de Coripata (escenas y bisección)
docs/              Estado de la extracción, notas del INE y hallazgos del código de Peñafiel
```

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
```

Los cálculos se hacen en Earth Engine con tareas por lotes que guardan tablas en los assets del proyecto; `descargar` las une y escribe `salidas/`. `procedencia.json` registra colecciones, filtros, escalas, versión de la librería y tareas de cada corrida.

Notas para reproducir exactamente:

- Todos los resultados se calcularon con `tileScale` 4. En `procedencia.json`, los registros anteriores al 10/11/2026 23:09 UTC listan el plan completo, no solo las tareas enviadas; el registro con `tileScale` 8 corresponde a un reenvío fallido de Coripata que no produjo resultados.
- Las geometrías se envían redondeadas a 6 decimales, salvo cuando el redondeo las vuelve inválidas. Solo Coripata (021402) se calculó con el polígono original; en Coroico la diferencia medida fue del orden de 10⁻⁸.
- El archivo `CARACTERÍSTICAS ECONÓMICAS.xlsx` del INE (62 MB) no se incluye por tamaño; se descarga de [cpv2024.ine.gob.bo](https://cpv2024.ine.gob.bo) (tabulados por municipio).

## Fuentes y licencias

- Límites municipales: Lab TecnoSocial (2026), *Unidades territoriales del nivel municipal de Bolivia 2024 (CPV-2024)*, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), uso referencial (no define jurisdicciones). [Sitio del conjunto de datos](https://lab-tecnosocial.github.io/municipios-bolivia-2024/).
- Censo 2024: Instituto Nacional de Estadística de Bolivia.
- Imágenes y productos satelitales: catálogo de Google Earth Engine (NOAA, ESA/Copernicus, Google, NASA/USGS), según los términos de cada conjunto de datos.
