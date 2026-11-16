# -*- coding: utf-8 -*-
"""
09_supuestos_distribucion.py  -  Revisión de supuestos de distribución del modelo principal

Uso:
    python 09_supuestos_distribucion.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

1. Normalidad de los residuos filtrados del SEM principal (GM_Error_Het, k = 5): Jarque-Bera y curtosis.
2. Robustez a la forma de la variable dependiente: el NBI es un porcentaje acotado (0–100); se estima el
   mismo SEM con logit(NBI/100) y se comparan signos y significancia con el modelo principal.

Salida: supuestos_distribucion.xlsx (S1 normalidad, S2 comparación NBI en % frente a logit).
"""
import argparse
import warnings

import esda
import numpy as np
import pandas as pd
import spreg
from libpysal.weights import KNN
from scipy import stats

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("centroides"); ap.add_argument("salida")
a = ap.parse_args()

df = pd.read_csv(a.base, dtype={"codigo_ine": str}).merge(
    pd.read_csv(a.centroides, dtype={"codigo_ine": str})[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]],
    on="codigo_ine", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
p = df.NBI / 100
df["logit_nbi"] = np.log(p / (1 - p))
XV = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
NOM = {"CONSTANTE": "Constante", "ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "Tasa de Ocupación",
       "ln_wc": "ln cobertura construida", "lambda": "λ"}
w = KNN.from_array(df[["x_aeqd_m", "y_aeqd_m"]].to_numpy(), k=5)
w.transform = "r"

modelos = {dep: spreg.GM_Error_Het(df[[dep]].to_numpy(), df[XV].to_numpy(), w) for dep in ("NBI", "logit_nbi")}

e = np.asarray(modelos["NBI"].e_filtered).ravel()
jb = stats.jarque_bera(e)
s1 = pd.DataFrame([
    {"Estadístico": "NBI: mínimo", "Valor": df.NBI.min()},
    {"Estadístico": "NBI: máximo", "Valor": df.NBI.max()},
    {"Estadístico": "NBI: asimetría", "Valor": df.NBI.skew()},
    {"Estadístico": "Residuos filtrados del SEM: Jarque-Bera", "Valor": jb.statistic},
    {"Estadístico": "Residuos filtrados del SEM: p de Jarque-Bera", "Valor": jb.pvalue},
    {"Estadístico": "Residuos filtrados del SEM: curtosis (normal = 3)", "Valor": stats.kurtosis(e, fisher=False)},
    {"Estadístico": "Residuos filtrados del SEM: asimetría", "Valor": stats.skew(e)},
])

filas = []
for dep, m in modelos.items():
    np.random.seed(20261113)
    mi = esda.Moran(np.asarray(m.e_filtered).ravel(), w, permutations=9999)
    for j, v in enumerate(["CONSTANTE"] + XV + ["lambda"]):
        filas.append({"Variable dependiente": "NBI (%)" if dep == "NBI" else "logit(NBI)", "Variable": NOM[v],
                      "Coeficiente": m.betas[j, 0], "EE robusto": m.std_err[j], "z": m.z_stat[j][0],
                      "p": m.z_stat[j][1], "I de Moran residuos filtrados": mi.I, "p Moran (perm.)": mi.p_sim})
s2 = pd.DataFrame(filas)

with pd.ExcelWriter(f"{a.salida.rstrip('/')}/supuestos_distribucion.xlsx", engine="openpyxl") as xw:
    s1.to_excel(xw, "S1_normalidad", index=False)
    s2.to_excel(xw, "S2_NBI_vs_logit", index=False)
pd.set_option("display.width", 200)
print(s1.to_string(index=False)); print(s2.to_string(index=False))
