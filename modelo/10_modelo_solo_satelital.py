# -*- coding: utf-8 -*-
"""
10_modelo_solo_satelital.py  -  Cálculo complementario: SEM solo con variables satelitales

Uso:
    python 10_modelo_solo_satelital.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

Pregunta: ¿cuánto del NBI municipal explican las variables que se pueden actualizar sin censo
(luminosidad nocturna, NDVI, MNDWI y cobertura construida) cuando se excluye la Tasa de Ocupación,
que proviene del propio Censo 2024? Sirve para acotar el lineamiento de seguimiento intercensal
(apartado 4.3), no para reemplazar al modelo principal.

Especificaciones comparadas, todas con la misma matriz que el modelo principal (k-NN, k = 5,
estandarizada por filas) y el mismo estimador (GM_Error_Het):
    A. Modelo principal: ln VIIRS, NDVI, MNDWI, TO, ln WorldCover
    B. Solo satelital:   ln VIIRS, NDVI, MNDWI, ln WorldCover
    C. Solo TO
El AIC se obtiene de ML_Error contando λ como parámetro: AIC = 2(k + 1) − 2 ln L.
El ajuste es dentro de la muestra; no es una validación de predicción fuera de la muestra.

Salida: etapa10_tablas.xlsx
"""
import sys
import warnings

import esda
import numpy as np
import pandas as pd
import spreg
import statsmodels.api as sm
from libpysal.weights import KNN

warnings.filterwarnings("ignore")
base_csv, cent_csv, out = sys.argv[1:4]
out = out.rstrip("/")
SEMILLA, PERMUTACIONES, K = 20261113, 9999, 5

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
NOM = {"ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "Tasa de ocupación",
       "ln_wc": "ln cobertura construida"}
ESPEC = {"A. Modelo principal": ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"],
         "B. Solo satelital (sin TO)": ["ln_viirs", "ndvi", "mndwi", "ln_wc"],
         "C. Solo TO": ["TO"]}

w = KNN.from_array(df[["x_aeqd_m", "y_aeqd_m"]].to_numpy(), k=K)
w.transform = "r"
y = df[["NBI"]].to_numpy()
n = len(y)

ajuste, coefs = [], []
for nombre, xv in ESPEC.items():
    X = df[xv].to_numpy()
    ols = sm.OLS(df.NBI, sm.add_constant(df[xv])).fit()
    het = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=xv)
    ml = spreg.ML_Error(y, X, w, name_y="NBI", name_x=xv)
    aic = 2 * (ml.k + 1) - 2 * ml.logll
    np.random.seed(SEMILLA)
    mi = esda.Moran(het.e_filtered.ravel(), w, permutations=PERMUTACIONES)
    # Proporción de la varianza del NBI que reproduce la parte sistemática Xβ del SEM
    xb = np.column_stack([np.ones(n), X]) @ het.betas[:-1]
    ajuste.append({"Especificación": nombre, "Variables": ", ".join(NOM[v] for v in xv),
                   "R² MCO": ols.rsquared, "R² ajustado MCO": ols.rsquared_adj,
                   "Pseudo-R² SEM (Het)": het.pr2, "λ (Het)": het.betas[-1, 0],
                   "Log-verosimilitud (ML)": ml.logll, "AIC (ML, cuenta λ)": aic,
                   "I de Moran residuos filtrados": mi.I, "p (perm.)": mi.p_sim,
                   "RMSE de Xβ (puntos de NBI)": float(np.sqrt(np.mean((y.ravel() - xb.ravel()) ** 2)))})
    for j, v in enumerate(["Constante"] + [NOM[x] for x in xv] + ["λ (error espacial)"]):
        coefs.append({"Especificación": nombre, "Variable": v, "Coeficiente": het.betas[j, 0],
                      "EE (Het)": het.std_err[j], "z": het.z_stat[j][0], "p": het.z_stat[j][1]})

t_aj, t_co = pd.DataFrame(ajuste), pd.DataFrame(coefs)
with pd.ExcelWriter(f"{out}/etapa10_tablas.xlsx", engine="openpyxl") as xw:
    t_aj.to_excel(xw, sheet_name="T_ajuste", index=False)
    t_co.to_excel(xw, sheet_name="T_coeficientes", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", lambda x: f"{x:,.4f}")
print(t_aj.drop(columns="Variables").to_string(index=False))
print(t_co.to_string(index=False))
