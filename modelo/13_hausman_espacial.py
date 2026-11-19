# -*- coding: utf-8 -*-
"""
13_hausman_espacial.py  -  Cálculo complementario: prueba de Hausman espacial (Pace y LeSage, 2008)

Uso:
    python 13_hausman_espacial.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

Idea: si el modelo de error espacial (SEM) está bien especificado, MCO y SEM son ambos consistentes para β
y sus estimaciones solo deberían diferir por azar; MCO es ineficiente y el SEM por máxima verosimilitud es
eficiente. Una diferencia grande indica mala especificación (por ejemplo, factores omitidos correlacionados
con las variables explicativas, o un proceso espacial distinto del SEM).

Estadístico, con B = I − λW y los valores de λ y σ² estimados por ML_Error:
    Var(β_SEM)          = σ² (X'B'BX)⁻¹
    Var(β_MCO | SEM)     = σ² (X'X)⁻¹ X'(B'B)⁻¹X (X'X)⁻¹          (varianza del MCO cuando el SEM es correcto)
    d = β_MCO − β_SEM;  H = d' [Var(β_MCO | SEM) − Var(β_SEM)]⁻¹ d  ~  χ²(p)
Se informa con p = 6 (constante y cinco pendientes) y, como variante, solo con las cinco pendientes.

Advertencia: Sen, Bera y Kao (2012) muestran que la potencia de esta prueba puede ser muy baja frente a un
modelo de rezago espacial (SAR); no rechazar no prueba que el SEM sea el modelo correcto.

Se calcula para k = 2 a 15 (k-NN estandarizada por filas, la matriz de la etapa 4); el modelo final usa k = 5.

Salida: etapa13_tablas.xlsx
"""
import sys
import warnings

import numpy as np
import pandas as pd
import spreg
import statsmodels.api as sm
from libpysal.weights import KNN
from scipy import stats

warnings.filterwarnings("ignore")
base_csv, cent_csv, out = sys.argv[1:4]
out = out.rstrip("/")
K_RANGO, K_PRINCIPAL = range(2, 16), 5

df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
XVARS = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
NOMBRES = ["Constante", "ln VIIRS (media anual)", "NDVI", "MNDWI", "Tasa de ocupación",
           "ln cobertura construida (WorldCover)"]
y = df[["NBI"]].to_numpy()
X1 = np.column_stack([np.ones(len(df)), df[XVARS].to_numpy()])
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
n, p = X1.shape
b_ols = np.linalg.lstsq(X1, y, rcond=None)[0]
assert np.allclose(b_ols.ravel(), sm.OLS(df.NBI, sm.add_constant(df[XVARS])).fit().params.to_numpy())


def hausman(d, V):
    H = (d.T @ np.linalg.solve(V, d)).item()
    ev = np.linalg.eigvalsh((V + V.T) / 2)
    return H, int(len(d)), float(stats.chi2.sf(H, len(d))), float(ev.min())


filas, coefs = [], []
for k in K_RANGO:
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    ml = spreg.ML_Error(y, df[XVARS].to_numpy(), w, name_y="NBI", name_x=XVARS)
    lam, s2 = float(np.ravel(ml.lam)[0]), float(np.ravel(ml.sig2)[0])
    b_sem = ml.betas[:-1]
    B = np.eye(n) - lam * w.full()[0]
    BX = B @ X1
    V_sem = s2 * np.linalg.inv(BX.T @ BX)
    XtXi = np.linalg.inv(X1.T @ X1)
    Omega = np.linalg.inv(B.T @ B)
    V_ols = s2 * XtXi @ X1.T @ Omega @ X1 @ XtXi
    D = V_ols - V_sem
    d = b_ols - b_sem
    H6, g6, p6, ev6 = hausman(d, D)
    H5, g5, p5, ev5 = hausman(d[1:], D[1:, 1:])
    filas.append({"k": k, "λ (ML)": lam, "σ² (ML)": s2,
                  "H (constante y pendientes)": H6, "gl": g6, "p": p6,
                  "H (solo pendientes)": H5, "gl (pendientes)": g5, "p (pendientes)": p5,
                  "Menor autovalor de V_MCO − V_SEM": ev6})
    if k == K_PRINCIPAL:
        for j, nom in enumerate(NOMBRES):
            z = d[j, 0] / np.sqrt(D[j, j]) if D[j, j] > 0 else np.nan
            coefs.append({"Variable": nom, "β MCO": b_ols[j, 0], "β SEM (ML)": b_sem[j, 0], "Diferencia": d[j, 0],
                          "EE de la diferencia": np.sqrt(D[j, j]), "z de la diferencia": z,
                          "p (2 colas)": 2 * stats.norm.sf(abs(z))})
t = pd.DataFrame(filas)
tc = pd.DataFrame(coefs)

with pd.ExcelWriter(f"{out}/etapa13_tablas.xlsx", engine="openpyxl") as xw:
    t.to_excel(xw, sheet_name="T_hausman_por_k", index=False)
    tc.to_excel(xw, sheet_name="T_diferencias_k5", index=False)

pd.set_option("display.width", 220)
print(t.round(4).to_string(index=False))
print(tc.round(4).to_string(index=False))
