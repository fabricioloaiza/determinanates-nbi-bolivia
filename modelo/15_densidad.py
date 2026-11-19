# -*- coding: utf-8 -*-
"""
15_densidad.py  -  Cálculo complementario: densidad de población frente a cobertura construida

Uso:
    python 15_densidad.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

Pregunta: la cobertura construida se expresa como porcentaje del área municipal, de modo que mezcla el
tamaño del municipio con la concentración de la población. ¿Qué pasa si se usa la densidad de población
del censo, ln(población 2024 / superficie en km²)?

Especificaciones (SEM, GM_Error_Het, k-NN estandarizada por filas):
    A. Modelo principal:            ln VIIRS, NDVI, MNDWI, TO, ln cobertura construida
    B. Densidad en lugar de la cobertura construida
    C. Ambas (con su VIF y su correlación)
AIC por ML_Error contando λ. Se estima para k = 2 a 15; el modelo final usa k = 5.
La población es la del Censo 2024 (columna «Población total» de la base) y la superficie, la del polígono
municipal (area_km2).

Salida: etapa15_tablas.xlsx
"""
import sys
import warnings

import numpy as np
import pandas as pd
import spreg
import statsmodels.api as sm
from libpysal.weights import KNN
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

warnings.filterwarnings("ignore")
base_csv, cent_csv, out = sys.argv[1:4]
out = out.rstrip("/")
K_RANGO, K_PRINCIPAL = range(2, 16), 5

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343 and (df["Población total"] > 0).all() and (df.area_km2 > 0).all()
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
df["ln_dens"] = np.log(df["Población total"] / df.area_km2)
NOM = {"const": "Constante", "ln_viirs": "ln VIIRS (media anual)", "ndvi": "NDVI", "mndwi": "MNDWI",
       "TO": "Tasa de ocupación", "ln_wc": "ln cobertura construida (WorldCover)",
       "ln_dens": "ln densidad de población (hab./km²)"}
BASE = ["ln_viirs", "ndvi", "mndwi", "TO"]
ESPEC = {"A. Modelo principal": BASE + ["ln_wc"],
         "B. Densidad en lugar de la cobertura construida": BASE + ["ln_dens"],
         "C. Cobertura construida y densidad": BASE + ["ln_wc", "ln_dens"]}
y = df[["NBI"]].to_numpy()
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()

desc = pd.DataFrame([{"Estadístico": "Correlación de Pearson ln cobertura construida – ln densidad",
                      "Valor": df[["ln_wc", "ln_dens"]].corr().iloc[0, 1]},
                     {"Estadístico": "Correlación de Spearman ln cobertura construida – ln densidad",
                      "Valor": stats.spearmanr(df.ln_wc, df.ln_dens)[0]},
                     {"Estadístico": "Media de ln densidad", "Valor": df.ln_dens.mean()},
                     {"Estadístico": "DE de ln densidad", "Valor": df.ln_dens.std()},
                     {"Estadístico": "Densidad mediana (hab./km²)", "Valor": float(np.exp(df.ln_dens.median()))}])
Xc = sm.add_constant(df[ESPEC["C. Cobertura construida y densidad"]])
vif = pd.DataFrame({"Variable": [NOM[v] for v in Xc.columns[1:]],
                    "VIF (especificación C)": [variance_inflation_factor(Xc.values, i) for i in range(1, Xc.shape[1])]})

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
            coefs.append({"k": k, "Especificación": nombre, "Variable": NOM[v], "Coeficiente": het.betas[j, 0],
                          "EE (Het)": het.std_err[j], "z": het.z_stat[j][0], "p": het.z_stat[j][1]})
tc, ta = pd.DataFrame(coefs), pd.DataFrame(ajuste)

res = []
for (e, v), g in tc[tc.Variable != "Constante"].groupby(["Especificación", "Variable"], sort=False):
    res.append({"Especificación": e, "Variable": v, "Coeficiente k = 5": g[g.k == K_PRINCIPAL].Coeficiente.iloc[0],
                "z k = 5": g[g.k == K_PRINCIPAL].z.iloc[0], "Mínimo": g.Coeficiente.min(), "Máximo": g.Coeficiente.max(),
                "k con p < 0,05": int((g.p < 0.05).sum()), "de": len(g)})
tr = pd.DataFrame(res)

with pd.ExcelWriter(f"{out}/etapa15_tablas.xlsx", engine="openpyxl") as xw:
    tc[tc.k == K_PRINCIPAL].to_excel(xw, sheet_name="T_coeficientes_k5", index=False)
    ta[ta.k == K_PRINCIPAL].to_excel(xw, sheet_name="T_ajuste_k5", index=False)
    tr.to_excel(xw, sheet_name="T_resumen_por_k", index=False)
    desc.to_excel(xw, sheet_name="T_descriptivos_densidad", index=False)
    vif.to_excel(xw, sheet_name="T_VIF_especificacion_C", index=False)
    tc.to_excel(xw, sheet_name="T_coeficientes_por_k", index=False)
    ta.to_excel(xw, sheet_name="T_ajuste_por_k", index=False)

pd.set_option("display.width", 220)
print(desc.round(3).to_string(index=False)); print(vif.round(2).to_string(index=False))
print(tc[tc.k == K_PRINCIPAL].round(3).to_string(index=False))
print(ta[ta.k == K_PRINCIPAL].round(3).to_string(index=False))
print(tr.round(3).to_string(index=False))
