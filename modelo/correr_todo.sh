#!/usr/bin/env bash
# Ejecuta las etapas del modelo en orden. Uso (desde la raíz del repositorio):
#   bash modelo/correr_todo.sh [carpeta_salida]
# Las tablas (xlsx) y figuras (png) van a la carpeta de salida (por defecto, salidas_modelo/).
set -euo pipefail
OUT="${1:-salidas_modelo}"
mkdir -p "$OUT"
R=datos/resultados; E=datos/espaciales
BASE=$R/base_analisis_343.csv; CENT=$E/centroides_municipios.csv
REINA=$E/vecinos_reina.csv; GEO=$E/municipios_simplificado.geojson

python modelo/00_verificar_datos.py "$BASE" "$GEO"
python modelo/01_descriptivos_mapas.py "$BASE" "$GEO" "$OUT"
python modelo/02_moran_lisa.py "$BASE" "$CENT" "$REINA" "$GEO" "$OUT"
python modelo/03_mco_lm.py "$BASE" "$CENT" "$GEO" "$OUT"
python modelo/04_modelo_sem.py "$BASE" "$CENT" "$GEO" "$OUT"
python modelo/05_robustez.py "$BASE" "$CENT" "$REINA" "$OUT" --altitud $R/altitud_srtm.csv
python modelo/06_hipotesis.py "$BASE" "$CENT" "$OUT/etapa5_tablas.xlsx" "$OUT"
python modelo/07_robustez_asalarizacion.py "$BASE" "$CENT" $R/asalarizacion_censo2024.csv "$OUT"
python modelo/08_cifras_complementarias.py "$BASE" "$CENT" "$REINA" $R/altitud_srtm.csv \
    $R/asalarizacion_censo2024.csv "$OUT" --etapa2 "$OUT/etapa2_tablas.xlsx"
python modelo/09_supuestos_distribucion.py "$BASE" "$CENT" "$OUT"
python modelo/10_modelo_solo_satelital.py "$BASE" "$CENT" "$OUT"
python modelo/11_sem_gmm_homocedastico.py "$BASE" "$CENT" "$OUT"
python modelo/12_lisa_k5.py "$BASE" "$CENT" "$GEO" "$OUT" --etapa2 "$OUT/etapa2_tablas.xlsx"
python modelo/13_hausman_espacial.py "$BASE" "$CENT" "$OUT"
python modelo/14_sdem.py "$BASE" "$CENT" "$OUT"
python modelo/15_densidad.py "$BASE" "$CENT" "$OUT"
if [ -f $R/viirs_cfcvg_2023.csv ]; then
    python modelo/16_viirs_cfcvg.py "$BASE" "$CENT" $R/viirs_cfcvg_2023.csv "$OUT"
else
    echo "Etapa 16 omitida: falta $R/viirs_cfcvg_2023.csv (ver extraccion/extraccion_viirs_cfcvg.py)"
fi
