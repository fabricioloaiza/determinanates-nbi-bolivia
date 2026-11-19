# -*- coding: utf-8 -*-
"""
14_sdem.py  -  Cálculo complementario: modelo Durbin espacial del error (SDEM) como prueba de robustez

Uso:
    python 14_sdem.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

SDEM:  NBI = Xβ + WXθ + u,  u = λWu + ε   (LeSage y Pace, 2009; Elhorst, 2010)
Agrega al SEM principal los rezagos espaciales de las cinco variables explicativas (promedio de los k vecinos).
Con W estandarizada por filas y sin rezago de la variable dependiente, el efecto directo de cada variable es β
y el indirecto (derrame desde los vecinos) es θ; el efecto total es β + θ.

Estimación:
    - Principal: spreg.GM_Error_Het con slx_lags = 1 (mismo estimador que el modelo principal).
    - Máxima verosimilitud: spreg.ML_Error con slx_lags = 1, para el AIC (contando λ) y la razón de
      verosimilitud frente al SEM sin rezagos (5 grados de libertad).
    - Prueba de Wald conjunta θ = 0 con la matriz de varianzas robusta de GM_Error_Het.
Se estima para k = 2 a 15; el modelo final usa k = 5.

Salida: etapa14_tablas.xlsx
"""
import sys
import warnings

import numpy as np
import pandas as pd
import spreg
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
NOM = {"ln_viirs": "ln VIIRS (media anual)", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "Tasa de ocupación",
       "ln_wc": "ln cobertura construida (WorldCover)"}
y = df[["NBI"]].to_numpy()
X = df[XVARS].to_numpy()
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
p = len(XVARS)


def aic_ml(m):
    # spreg 1.9.2 no cuenta λ en el AIC de ML_Error (ver etapa 4): AIC = 2(k + 1) − 2 ln L
    return 2 * (m.k + 1) - 2 * float(np.ravel(m.logll)[0])


filas_coef, filas_ajuste = [], []
for k in K_RANGO:
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    sem = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=XVARS)
    sdem = spreg.GM_Error_Het(y, X, w, slx_lags=1, name_y="NBI", name_x=XVARS)
    ml_sem = spreg.ML_Error(y, X, w, name_y="NBI", name_x=XVARS)
    ml_sdem = spreg.ML_Error(y, X, w, slx_lags=1, name_y="NBI", name_x=XVARS)
    nb = sdem.betas.shape[0]
    assert nb == 1 + 2 * p + 1, sdem.name_x
    b = sdem.betas[:, 0]
    V = sdem.vm
    # Orden de spreg: constante, X (p), WX (p), λ
    iX, iWX = list(range(1, 1 + p)), list(range(1 + p, 1 + 2 * p))
    th = b[iWX]
    Vth = V[np.ix_(iWX, iWX)]
    wald = float(th @ np.linalg.solve(Vth, th))
    lr = 2 * (float(np.ravel(ml_sdem.logll)[0]) - float(np.ravel(ml_sem.logll)[0]))
    filas_ajuste.append({"k": k, "λ SEM (Het)": sem.betas[-1, 0], "λ SDEM (Het)": b[-1],
                         "Pseudo-R² SEM (Het)": sem.pr2, "Pseudo-R² SDEM (Het)": sdem.pr2,
                         "Wald θ = 0 (Het)": wald, "gl": p, "p Wald": float(stats.chi2.sf(wald, p)),
                         "AIC SEM (ML)": aic_ml(ml_sem), "AIC SDEM (ML)": aic_ml(ml_sdem),
                         "AIC SDEM − AIC SEM": aic_ml(ml_sdem) - aic_ml(ml_sem),
                         "LR SDEM frente a SEM (ML)": lr, "p LR": float(stats.chi2.sf(lr, p))})
    for j, v in enumerate(XVARS):
        ib_, it_ = iX[j], iWX[j]
        bt, se_b = b[ib_], np.sqrt(V[ib_, ib_])
        tt, se_t = b[it_], np.sqrt(V[it_, it_])
        tot = bt + tt
        se_tot = np.sqrt(V[ib_, ib_] + V[it_, it_] + 2 * V[ib_, it_])
        bs, se_bs = sem.betas[1 + j, 0], sem.std_err[1 + j]
        filas_coef.append({"k": k, "Variable": NOM[v],
                           "β SEM (Het)": bs, "z β SEM": bs / se_bs, "p β SEM": 2 * stats.norm.sf(abs(bs / se_bs)),
                           "β SDEM (directo)": bt, "EE β": se_b, "z β": bt / se_b, "p β": 2 * stats.norm.sf(abs(bt / se_b)),
                           "θ SDEM (indirecto, WX)": tt, "EE θ": se_t, "z θ": tt / se_t, "p θ": 2 * stats.norm.sf(abs(tt / se_t)),
                           "Total β + θ": tot, "EE total": se_tot, "z total": tot / se_tot,
                           "p total": 2 * stats.norm.sf(abs(tot / se_tot)),
                           "Mismo signo y decisión al 5 % que el SEM (β)": bool(np.sign(bt) == np.sign(bs) and
                                                                               ((2 * stats.norm.sf(abs(bt / se_b)) < 0.05) ==
                                                                                (2 * stats.norm.sf(abs(bs / se_bs)) < 0.05)))})
    if k == K_PRINCIPAL:
        print(sdem.summary)

tc, ta = pd.DataFrame(filas_coef), pd.DataFrame(filas_ajuste)
res = []
for v, g in tc.groupby("Variable", sort=False):
    res.append({"Variable": v, "k con β significativo (SDEM)": int((g["p β"] < 0.05).sum()),
                "k con θ significativo": int((g["p θ"] < 0.05).sum()),
                "k con mismo signo y decisión que el SEM": int(g["Mismo signo y decisión al 5 % que el SEM (β)"].sum()),
                "β mínimo": g["β SDEM (directo)"].min(), "β máximo": g["β SDEM (directo)"].max(), "de": len(g)})
tr = pd.DataFrame(res)

with pd.ExcelWriter(f"{out}/etapa14_tablas.xlsx", engine="openpyxl") as xw:
    tc[tc.k == K_PRINCIPAL].to_excel(xw, sheet_name="T_coeficientes_k5", index=False)
    ta.to_excel(xw, sheet_name="T_ajuste_por_k", index=False)
    tc.to_excel(xw, sheet_name="T_coeficientes_por_k", index=False)
    tr.to_excel(xw, sheet_name="T_resumen_por_variable", index=False)

pd.set_option("display.width", 250)
print(tc[tc.k == K_PRINCIPAL].round(3).to_string(index=False))
print(ta.round(3).to_string(index=False))
print(tr.round(3).to_string(index=False))
