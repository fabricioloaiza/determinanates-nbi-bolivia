# -*- coding: utf-8 -*-
"""
16_viirs_cfcvg.py  -  Cálculo complementario: VIIRS con y sin los píxeles sin cobertura despejada (cf_cvg = 0)

Uso:
    python 16_viirs_cfcvg.py <base_analisis_343.csv> <centroides_municipios.csv>
                             <viirs_cfcvg_2023.csv> <carpeta_salida>

<viirs_cfcvg_2023.csv> sale de extraccion/extraccion_viirs_cfcvg.py (comando descargar).

Desde el 19/11/2026 la variable principal es la media anual calculada solo con píxeles observados
(cf_cvg > 0; preparacion/viirs_principal_cfcvg.py). En la extracción original, los píxeles con cf_cvg = 0
de un mes entraban con avg_rad = 0 en la media municipal de ese mes. Esta etapa compara el modelo principal
con la variable anterior (sin máscara) y con la versión ponderada por cf_cvg.

Pasos:
    0. Control: viirs_media_anual de la base = viirs_media_anual_cf del CSV, y viirs_media_anual_sin_mascara
       de la base = viirs_media_anual_orig del CSV. Si no, el script se detiene.
    1. Descriptivos del cambio (con máscara frente a sin máscara): diferencia relativa, municipios con meses
       sin ningún píxel observado, correlación de los logaritmos.
    2. SEM (GM_Error_Het, k-NN estandarizada por filas, k = 2 a 15; principal k = 5):
         A. Modelo principal (ln VIIRS con máscara cf_cvg > 0, la columna de la base)
         B. ln VIIRS sin máscara (variable anterior, viirs_media_anual_sin_mascara)
         C. ln VIIRS ponderada por cf_cvg en cada píxel
       AIC por ML_Error contando λ.
    (Antes del 19/11/2026, A era la variable sin máscara y B la con máscara.)

Salida: etapa16_tablas.xlsx
"""
import sys
import warnings

import numpy as np
import pandas as pd
import spreg
from libpysal.weights import KNN
from scipy import stats

warnings.filterwarnings("ignore")
base_csv, cent_csv, cf_csv, out = sys.argv[1:5]
out = out.rstrip("/")
K_RANGO, K_PRINCIPAL = range(2, 16), 5
TOL_REPRODUCCION = 1e-3   # diferencia relativa máxima admitida entre el CSV reextraído y la base

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
cf = pd.read_csv(cf_csv, dtype={"codigo_ine": str})
CF_COLS = ["viirs_media_anual_orig", "viirs_media_anual_cf", "viirs_pix_media_pond_cf", "viirs_meses_sin_cobertura"]
df = (df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
        .merge(cf[["codigo_ine"] + CF_COLS + [c for c in cf.columns if c.startswith("viirs_frac_valida_m")]],
               on="codigo_ine", how="left", validate="one_to_one"))
assert len(df) == 343 and df[CF_COLS[:3]].notna().all().all(), "Faltan municipios en la reextracción"

# ------------------------------------------------------------------ 0. control de reproducción
assert "viirs_media_anual_sin_mascara" in df, "La base no tiene viirs_media_anual_sin_mascara (preparacion/viirs_principal_cfcvg.py)"
rel_cf = (df.viirs_media_anual_cf / df.viirs_media_anual - 1).abs()
rel_orig = (df.viirs_media_anual_orig / df.viirs_media_anual_sin_mascara - 1).abs()
control = pd.DataFrame([{"Control": "Máx. |diferencia relativa| viirs_media_anual (base) vs. viirs_media_anual_cf (CSV)", "Valor": rel_cf.max()},
                        {"Control": "Máx. |diferencia relativa| viirs_media_anual_sin_mascara (base) vs. viirs_media_anual_orig (CSV)", "Valor": rel_orig.max()},
                        {"Control": "Municipios con diferencia > tolerancia", "Valor": int(((rel_cf > TOL_REPRODUCCION) | (rel_orig > TOL_REPRODUCCION)).sum())},
                        {"Control": "Tolerancia", "Valor": TOL_REPRODUCCION}])
print(control.to_string(index=False))
if max(rel_cf.max(), rel_orig.max()) > TOL_REPRODUCCION:
    sys.exit("La base no coincide con viirs_cfcvg_2023.csv. Revisa la preparación antes de comparar; "
             "no se estimó ningún modelo.")

# ------------------------------------------------------------------ 1. descriptivos del cambio
assert (df.viirs_media_anual_cf > 0).all() and (df.viirs_pix_media_pond_cf > 0).all(), "Hay valores ≤ 0; no se puede usar ln"
df["ln_viirs"] = np.log(df.viirs_media_anual)                       # principal: con máscara cf_cvg > 0
df["ln_viirs_sin"] = np.log(df.viirs_media_anual_sin_mascara)        # variable anterior, sin máscara
df["ln_viirs_pond"] = np.log(df.viirs_pix_media_pond_cf)
df["ln_wc"] = np.log(df.wc_pct)
df["cambio_pct"] = (df.viirs_media_anual / df.viirs_media_anual_sin_mascara - 1) * 100   # con máscara frente a sin máscara
frac = [c for c in df.columns if c.startswith("viirs_frac_valida_m")]
df["frac_valida_min"] = df[frac].min(axis=1) if frac else np.nan
df["meses_frac_menor_90"] = (df[frac] < 0.9).sum(axis=1) if frac else np.nan

desc = pd.DataFrame([
    {"Estadístico": "Correlación de Pearson ln VIIRS sin máscara – ln VIIRS cf_cvg > 0 (principal)", "Valor": df[["ln_viirs_sin", "ln_viirs"]].corr().iloc[0, 1]},
    {"Estadístico": "Correlación de Spearman VIIRS sin máscara – VIIRS cf_cvg > 0 (principal)", "Valor": stats.spearmanr(df.viirs_media_anual_sin_mascara, df.viirs_media_anual)[0]},
    {"Estadístico": "Correlación de Pearson ln VIIRS cf_cvg > 0 (principal) – ln VIIRS ponderada por cf_cvg", "Valor": df[["ln_viirs", "ln_viirs_pond"]].corr().iloc[0, 1]},
    {"Estadístico": "Cambio relativo mediano (%)", "Valor": df.cambio_pct.median()},
    {"Estadístico": "Cambio relativo máximo (%)", "Valor": df.cambio_pct.max()},
    {"Estadístico": "Cambio relativo mínimo (%)", "Valor": df.cambio_pct.min()},
    {"Estadístico": "Municipios con cambio > 1 %", "Valor": int((df.cambio_pct.abs() > 1).sum())},
    {"Estadístico": "Municipios con cambio > 5 %", "Valor": int((df.cambio_pct.abs() > 5).sum())},
    {"Estadístico": "Municipios con al menos un mes sin ningún píxel observado", "Valor": int((df.viirs_meses_sin_cobertura > 0).sum())},
    {"Estadístico": "Municipios con algún mes con < 90 % de píxeles observados", "Valor": int((df.meses_frac_menor_90 > 0).sum())},
])
dep = df.groupby("Departamento").agg(municipios=("codigo_ine", "size"), cambio_mediano_pct=("cambio_pct", "median"),
                                   cambio_max_pct=("cambio_pct", "max"),
                                   con_meses_parciales=("meses_frac_menor_90", lambda s: int((s > 0).sum()))).reset_index()
top = (df.sort_values("cambio_pct", ascending=False)
         [["codigo_ine", "Departamento", "Municipio/TIOC", "viirs_media_anual_sin_mascara", "viirs_media_anual", "cambio_pct",
           "viirs_meses_sin_cobertura", "meses_frac_menor_90", "frac_valida_min"]].head(25))

# ------------------------------------------------------------------ 2. SEM
NOM = {"const": "Constante", "ln_viirs": "ln VIIRS (media anual, cf_cvg > 0; principal)", "ln_viirs_sin": "ln VIIRS (sin máscara; anterior)",
       "ln_viirs_pond": "ln VIIRS (ponderada por cf_cvg)", "ndvi": "NDVI", "mndwi": "MNDWI",
       "TO": "Tasa de ocupación", "ln_wc": "ln cobertura construida (WorldCover)"}
RESTO = ["ndvi", "mndwi", "TO", "ln_wc"]
ESPEC = {"A. Modelo principal": ["ln_viirs"] + RESTO,
         "B. VIIRS sin máscara (anterior)": ["ln_viirs_sin"] + RESTO,
         "C. VIIRS ponderada por cf_cvg": ["ln_viirs_pond"] + RESTO}
y = df[["NBI"]].to_numpy()
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()

coefs, ajuste = [], []
for k in K_RANGO:
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    for nombre, xv in ESPEC.items():
        X = df[xv].to_numpy()
        het = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=xv)
        ml = spreg.ML_Error(y, X, w, name_y="NBI", name_x=xv)
        aic = 2 * (ml.k + 1) - 2 * float(np.ravel(ml.logll)[0])
        ajuste.append({"k": k, "Especificación": nombre, "Pseudo-R² (Het)": het.pr2, "λ (Het)": het.betas[-1, 0],
                       "AIC (ML, cuenta λ)": aic})
        for j, v in enumerate(["const"] + xv):
            # La fila de VIIRS se rotula igual en las tres especificaciones para poder compararlas.
            coefs.append({"k": k, "Especificación": nombre, "Variable": "ln VIIRS" if v.startswith("ln_viirs") else NOM[v],
                          "Definición": NOM[v], "Coeficiente": het.betas[j, 0], "EE (Het)": het.std_err[j],
                          "z": het.z_stat[j][0], "p": het.z_stat[j][1]})
tc, ta = pd.DataFrame(coefs), pd.DataFrame(ajuste)

res = []
for (e, v), g in tc[tc.Variable != "Constante"].groupby(["Especificación", "Variable"], sort=False):
    g5 = g[g.k == K_PRINCIPAL]
    res.append({"Especificación": e, "Variable": v, "Coeficiente k = 5": g5.Coeficiente.iloc[0], "z k = 5": g5.z.iloc[0],
                "p k = 5": g5.p.iloc[0], "Mínimo": g.Coeficiente.min(), "Máximo": g.Coeficiente.max(),
                "k con p < 0,05": int((g.p < 0.05).sum()), "de": len(g)})
tr = pd.DataFrame(res)

# Diferencia de coeficientes respecto del modelo principal, por k
piv = tc.pivot_table(index=["k", "Variable"], columns="Especificación", values="Coeficiente").reset_index()
for e in list(ESPEC)[1:]:
    piv[f"Dif. % {e[:1]} vs A"] = (piv[e] / piv["A. Modelo principal"] - 1) * 100
dif = piv

with pd.ExcelWriter(f"{out}/etapa16_tablas.xlsx", engine="openpyxl") as xw:
    control.to_excel(xw, sheet_name="T_control_reproduccion", index=False)
    desc.to_excel(xw, sheet_name="T_descriptivos_cambio", index=False)
    dep.to_excel(xw, sheet_name="T_cambio_por_departamento", index=False)
    top.to_excel(xw, sheet_name="T_25_mayores_cambios", index=False)
    tc[tc.k == K_PRINCIPAL].to_excel(xw, sheet_name="T_coeficientes_k5", index=False)
    ta[ta.k == K_PRINCIPAL].to_excel(xw, sheet_name="T_ajuste_k5", index=False)
    tr.to_excel(xw, sheet_name="T_resumen_por_k", index=False)
    dif.to_excel(xw, sheet_name="T_diferencias_por_k", index=False)
    tc.to_excel(xw, sheet_name="T_coeficientes_por_k", index=False)
    ta.to_excel(xw, sheet_name="T_ajuste_por_k", index=False)

pd.set_option("display.width", 220)
for t in (desc, dep, top.head(10), tc[tc.k == K_PRINCIPAL], ta[ta.k == K_PRINCIPAL], tr):
    print(t.round(4).to_string(index=False), "\n")
print("Máx. |dif. %| de coeficientes B vs A (sin constante):",
      round(dif[dif.Variable != "Constante"]["Dif. % B vs A"].abs().max(), 2))
