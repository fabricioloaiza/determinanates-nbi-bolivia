# -*- coding: utf-8 -*-
"""Pone en la base del modelo la luminosidad nocturna calculada solo con píxeles observados (cf_cvg > 0).

Uso:
    python preparacion/viirs_principal_cfcvg.py <base_analisis_343.csv> <viirs_cfcvg_2023.csv> <salida.csv>

Decisión (19/11/2026): en los compuestos mensuales VCMSLCFG, un píxel sin observaciones despejadas en el mes
tiene avg_rad = 0 y no significa ausencia de luz. La variable del modelo pasa a ser la media de las doce
medias municipales mensuales calculadas solo con los píxeles con cf_cvg > 0 (la misma construcción que antes,
sin esos ceros). Cambios en la base:
    viirs_media_anual             ← viirs_media_anual_cf (extraccion/extraccion_viirs_cfcvg.py)
    viirs_max_mensual_zonal       ← máximo de las doce medias mensuales con la misma máscara
    viirs_media_anual_sin_mascara  columna nueva con la variable anterior (para la Etapa 16)
Las demás columnas (incluidas viirs_avg_rad_max y viirs_anual_masked) no cambian.

Antes de reemplazar, comprueba que la media sin máscara reextraída reproduce la columna de la base.
"""
import sys

import pandas as pd

base_csv, cf_csv, salida = sys.argv[1:4]
TOL = 1e-3

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cf = pd.read_csv(cf_csv, dtype={"codigo_ine": str})
if "viirs_media_anual_sin_mascara" in df:
    sys.exit("La base ya tiene la variable corregida; no se aplica dos veces.")
meses = [f"viirs_cf_m{m:02d}" for m in range(1, 13)]
cf["viirs_max_mensual_zonal_cf"] = cf[meses].max(axis=1)
d = df.merge(cf[["codigo_ine", "viirs_media_anual_orig", "viirs_media_anual_cf", "viirs_max_mensual_zonal_cf"]],
             on="codigo_ine", how="left", validate="one_to_one")
assert len(d) == 343 and d[["viirs_media_anual_orig", "viirs_media_anual_cf"]].notna().all().all()
rel = (d.viirs_media_anual_orig / d.viirs_media_anual - 1).abs().max()
if rel > TOL:
    sys.exit(f"La reextracción sin máscara no reproduce la base (diferencia relativa máxima {rel:.2e}).")
assert (d.viirs_media_anual_cf >= d.viirs_media_anual - 1e-9).all(), "La máscara solo puede quitar ceros"

pos = df.columns.get_loc("viirs_media_anual")
df.insert(pos + 1, "viirs_media_anual_sin_mascara", df.viirs_media_anual)
df["viirs_media_anual"] = d.viirs_media_anual_cf.to_numpy()
df["viirs_max_mensual_zonal"] = d.viirs_max_mensual_zonal_cf.to_numpy()
df.to_csv(salida, index=False, encoding="utf-8")
print(f"Control de reproducción: {rel:.2e}. Base escrita en {salida}.")
print(df[["viirs_media_anual_sin_mascara", "viirs_media_anual", "viirs_max_mensual_zonal"]].describe().round(4).to_string())
