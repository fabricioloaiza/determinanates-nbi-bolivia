# -*- coding: utf-8 -*-
"""
00_verificar_datos.py
Comprueba la integridad de la base de análisis antes de cualquier estimación.

Uso:
    python 00_verificar_datos.py <base_analisis_343.csv> <municipios_simplificado.geojson>

Verifica: (1) estructura y claves, (2) coherencia interna entre columnas,
(3) que se reproducen las cifras ya documentadas en el proyecto
(estado_extraccion_gee.md y datos_ine_censo2024.md).
"""
import json
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

base_csv, geojson = sys.argv[1], sys.argv[2]

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
ok = True


def check(nombre, condicion, detalle=""):
    global ok
    ok = ok and bool(condicion)
    print(f"[{'OK' if condicion else 'FALLA'}] {nombre} {detalle}")


# ---------- 1. Estructura y claves ----------
print("== 1. Estructura ==")
check("343 filas", len(df) == 343, f"(n={len(df)})")
# antes 21 (VIIRS sin máscara); se agrega viirs_media_anual_sin_mascara
check("22 columnas", df.shape[1] == 22, f"(cols={df.shape[1]})")
check("codigo_ine único y de 6 dígitos",
      df.codigo_ine.is_unique and df.codigo_ine.str.fullmatch(r"\d{6}").all())
num = df.drop(columns=["codigo_ine", "Departamento", "Municipio/TIOC"])
check("sin valores faltantes", not num.isna().any().any())
with open(geojson, encoding="utf-8") as f:
    cod_geo = {ft["properties"]["codigo_ine"] for ft in json.load(f)["features"]}
check("mismos 343 códigos que el geojson", cod_geo == set(df.codigo_ine))
print(df.Departamento.value_counts().sort_index().to_string())

# ---------- 2. Coherencia interna ----------
print("\n== 2. Coherencia interna ==")
r = df.dw_pct / df.wc_pct
check("ratio_dw_wc = dw_pct / wc_pct", np.allclose(r, df.ratio_dw_wc, rtol=1e-9),
      f"(dif. rel. máx. {np.max(np.abs(r / df.ratio_dw_wc - 1)):.1e})")
a = df.wc_valido_m2 / (df.area_km2 * 1e6)
check("área válida WC ≈ área del municipio", np.allclose(a, 1, atol=1e-3),
      f"(rango {a.min():.5f}–{a.max():.5f})")
check("área válida DW ≤ área válida WC", (df.dw_valido_m2 <= df.wc_valido_m2 * (1 + 1e-12)).all())
# Antes (VIIRS sin máscara): una sola comprobación «media anual ≤ máx. mensual zonal ≤ máx. anual por píxel».
# Con la máscara cf_cvg > 0 (19/11/2026) la segunda desigualdad ya no tiene por qué cumplirse: el máximo
# mensual zonal promedia solo los píxeles observados de cada mes y viirs_avg_rad_max promedia todos los
# píxeles sin máscara. Se comprueba la cadena con la variable sin máscara y se informa la otra.
check("VIIRS: media anual ≤ máx. mensual zonal",
      (df.viirs_media_anual <= df.viirs_max_mensual_zonal + 1e-12).all())
check("VIIRS sin máscara: media anual ≤ máx. anual por píxel",
      (df.viirs_media_anual_sin_mascara <= df.viirs_avg_rad_max + 1e-12).all())
_sup = df.loc[df.viirs_max_mensual_zonal > df.viirs_avg_rad_max + 1e-12, "Municipio/TIOC"].tolist()
print(f"[INFO] máx. mensual zonal con máscara > máx. anual por píxel sin máscara en {len(_sup)} municipios: {_sup}")
check("NBI y TO entre 0 y 100", df.NBI.between(0, 100).all() and df.TO.between(0, 100).all())
check("NDVI y MNDWI entre -1 y 1", df.ndvi.between(-1, 1).all() and df.mndwi.between(-1, 1).all())

# ---------- 3. Cifras documentadas ----------
print("\n== 3. Cifras documentadas en el proyecto ==")


def cerca(x, esperado, tol):
    return abs(x - esperado) <= tol


sp = lambda x, y: stats.spearmanr(x, y)[0]
check("NBI media 51,2", cerca(df.NBI.mean(), 51.2, 0.05), f"-> {df.NBI.mean():.3f}")
check("NBI desviación 20,4", cerca(df.NBI.std(ddof=1), 20.4, 0.05), f"-> {df.NBI.std(ddof=1):.3f}")
check("NBI rango 7,0–94,6", cerca(df.NBI.min(), 7.0, 0.05) and cerca(df.NBI.max(), 94.6, 0.05),
      f"-> {df.NBI.min():.2f}–{df.NBI.max():.2f}")
check("TO media 75,9", cerca(df.TO.mean(), 75.9, 0.05), f"-> {df.TO.mean():.3f}")
check("TO desviación 6,2", cerca(df.TO.std(ddof=1), 6.2, 0.05), f"-> {df.TO.std(ddof=1):.3f}")
check("r(NBI, TO) = +0,63", cerca(df.NBI.corr(df.TO), 0.63, 0.005), f"-> {df.NBI.corr(df.TO):.4f}")
check("wc_pct media 0,97; rango 0,0008–39,3",
      cerca(df.wc_pct.mean(), 0.97, 0.005) and cerca(df.wc_pct.min(), 0.0008, 5e-5)
      and cerca(df.wc_pct.max(), 39.3, 0.05),
      f"-> {df.wc_pct.mean():.4f}; {df.wc_pct.min():.5f}–{df.wc_pct.max():.2f}")
check("dw_pct media 1,97; rango 0,005–74,3",
      cerca(df.dw_pct.mean(), 1.97, 0.005) and cerca(df.dw_pct.min(), 0.005, 5e-4)
      and cerca(df.dw_pct.max(), 74.3, 0.05),
      f"-> {df.dw_pct.mean():.4f}; {df.dw_pct.min():.5f}–{df.dw_pct.max():.2f}")
# antes 0,19 (VIIRS sin máscara)
check("viirs_media_anual mínimo 0,2454", cerca(df.viirs_media_anual.min(), 0.2454, 0.0005),
      f"-> {df.viirs_media_anual.min():.4f}")
n_bajo = int((df.viirs_anual_masked < 0.05).sum())
ceros = sorted(df.loc[df.viirs_anual_masked == 0, "Municipio/TIOC"])
check("VIIRS enmascarado < 0,05 en 207 municipios", n_bajo == 207, f"-> {n_bajo}")
check("VIIRS enmascarado = 0 en Puerto Siles e Ingavi", ceros == ["Ingavi", "Puerto Siles"], f"-> {ceros}")
check("r(viirs_media_anual, viirs_anual_masked) = 0,84",
      cerca(df.viirs_media_anual.corr(df.viirs_anual_masked), 0.84, 0.2),
      f"-> Pearson {df.viirs_media_anual.corr(df.viirs_anual_masked):.4f}; "
      f"Spearman {sp(df.viirs_media_anual, df.viirs_anual_masked):.4f}")
check("MODIS: 112 municipios con 0 % urbano", int((df.modis_auo == 0).sum()) == 112,
      f"-> {int((df.modis_auo == 0).sum())}")
check("Spearman(viirs_avg_rad_max, NDVI) ≈ +0,30", cerca(sp(df.viirs_avg_rad_max, df.ndvi), 0.295, 0.01),
      f"-> {sp(df.viirs_avg_rad_max, df.ndvi):.4f}")
# antes -0,05 (VIIRS sin máscara)
check("Spearman(viirs_media_anual, NDVI) ≈ 0,0184", cerca(sp(df.viirs_media_anual, df.ndvi), 0.0184, 0.0005),
      f"-> {sp(df.viirs_media_anual, df.ndvi):.4f}")
check("Spearman(WC, DW) = 0,92", cerca(sp(df.wc_pct, df.dw_pct), 0.92, 0.005), f"-> {sp(df.wc_pct, df.dw_pct):.4f}")
# antes 0,77 (VIIRS sin máscara)
check("Spearman(log VIIRS, log WC) = 0,7785", cerca(sp(df.viirs_media_anual, df.wc_pct), 0.7785, 0.0005),
      f"-> {sp(df.viirs_media_anual, df.wc_pct):.4f}")
check("asimetría WC: 7,98 en nivel y 0,17 en log",
      cerca(stats.skew(df.wc_pct, bias=False), 7.98, 0.05) and cerca(stats.skew(np.log(df.wc_pct), bias=False), 0.17, 0.05)
      or cerca(stats.skew(df.wc_pct), 7.98, 0.05) and cerca(stats.skew(np.log(df.wc_pct)), 0.17, 0.05),
      f"-> nivel {stats.skew(df.wc_pct):.3f} (sesgada) / {stats.skew(df.wc_pct, bias=False):.3f} (corregida); "
      f"log {stats.skew(np.log(df.wc_pct)):.3f} / {stats.skew(np.log(df.wc_pct), bias=False):.3f}")
check("DW: 3 municipios con menos de 5 observaciones por píxel", int((df.dw_obs_media < 5).sum()) == 3,
      f"-> {int((df.dw_obs_media < 5).sum())}")
check("DW: en 45 municipios el área válida es < 99 % de la de WC",
      int((df.dw_valido_m2 / df.wc_valido_m2 < 0.99).sum()) == 45,
      f"-> {int((df.dw_valido_m2 / df.wc_valido_m2 < 0.99).sum())}")
# La nota de extracción decía 8; la base da 9 (discrepancia de documentación registrada en estado_modelo.md, Etapa 0)
check("9 municipios con menos de 15 observaciones Sentinel-2 por píxel", int((df.obs_validas < 15).sum()) == 9,
      f"-> {int((df.obs_validas < 15).sum())}")


def mco(construido):
    X = pd.DataFrame({"log_viirs": np.log(df.viirs_media_anual), "ndvi": df.ndvi, "mndwi": df.mndwi,
                      "TO": df.TO, "construido": construido})
    return sm.OLS(df.NBI, sm.add_constant(X)).fit(cov_type="HC1")


m_log, m_niv, m_dw = mco(np.log(df.wc_pct)), mco(df.wc_pct), mco(np.log(df.dw_pct))
# antes -6,51 (t -8,6) (VIIRS sin máscara)
check("MCO de referencia: log WC = -6,57 (t -8,79)",
      cerca(m_log.params["construido"], -6.567, 0.01) and cerca(m_log.tvalues["construido"], -8.79, 0.05),
      f"-> {m_log.params['construido']:.3f} (t {m_log.tvalues['construido']:.2f})")
# antes -0,56 (t -0,34) (VIIRS sin máscara)
check("MCO de referencia: log VIIRS = -0,38 (t -0,24)",
      cerca(m_log.params["log_viirs"], -0.380, 0.01) and cerca(m_log.tvalues["log_viirs"], -0.24, 0.01),
      f"-> {m_log.params['log_viirs']:.3f} (t {m_log.tvalues['log_viirs']:.2f})")
# antes +1,49 (t 6,3) (VIIRS sin máscara)
check("MCO con WC en nivel: +1,47 (t 6,24)",
      cerca(m_niv.params["construido"], 1.473, 0.01) and cerca(m_niv.tvalues["construido"], 6.24, 0.05),
      f"-> {m_niv.params['construido']:.3f} (t {m_niv.tvalues['construido']:.2f})")
# antes -5,45 (t -6,9) (VIIRS sin máscara)
check("MCO con log DW: -5,57 (t -7,00)",
      cerca(m_dw.params["construido"], -5.565, 0.01) and cerca(m_dw.tvalues["construido"], -7.00, 0.05),
      f"-> {m_dw.params['construido']:.3f} (t {m_dw.tvalues['construido']:.2f})")
cook = m_log.get_influence().cooks_distance[0]
i_max = int(np.argmax(cook))
check("observación más influyente: Uru Chipaya (Cook 0,11)",
      df.codigo_ine[i_max] == "040903" and cerca(cook[i_max], 0.11, 0.005),
      f"-> {df['Municipio/TIOC'][i_max]} ({cook[i_max]:.3f})")

print("\nRESULTADO:", "todas las comprobaciones pasan" if ok else "HAY COMPROBACIONES QUE FALLAN")
sys.exit(0 if ok else 1)
