# -*- coding: utf-8 -*-
"""
07_robustez_asalarizacion.py  -  Modelo de robustez con la tasa de asalarización (apartado 3.3.2)

Uso:
    python 07_robustez_asalarizacion.py <base_analisis_343.csv> <centroides_municipios.csv>
                                        <asalarizacion_censo2024.csv> <carpeta_salida>

Reemplaza la Tasa de Ocupación (TO) por la tasa de asalarización (ASAL) y conserva la especificación
de la ecuación (12), la matriz (k-NN, k = 5) y el estimador (GM_Error_Het), como dice el capítulo III.
Las dos variables no entran juntas (miden el mismo fenómeno y están fuertemente correlacionadas).
Sensibilidad adicional: ASAL con todos los ocupados en el denominador (cota inferior, supone que ningún
ocupado sin categoría especificada es asalariado).

Salidas: etapa7_tablas.xlsx (T33–T36) y fig22_comparacion_TO_ASAL.png.
"""
import argparse
import warnings

import esda
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import spreg
from libpysal.weights import KNN
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("centroides"); ap.add_argument("asal"); ap.add_argument("salida")
a = ap.parse_args()
out = a.salida.rstrip("/")

K, SEMILLA, PERMUTACIONES = 5, 20261113, 9999
Z2 = stats.norm.ppf(0.975)
TINTA, GRIS = "#222222", "#6b6b6b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})
coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))

# ------------------------------------------------------------------ datos
df = pd.read_csv(a.base, dtype={"codigo_ine": str})
cent = pd.read_csv(a.centroides, dtype={"codigo_ine": str})
asal = pd.read_csv(a.asal, dtype={"codigo_ine": str})
df = (df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
        .merge(asal[["codigo_ine", "asal_pct", "asalariados", "ocupados_c4", "pct_cuenta_propia",
                     "pct_familiar_sin_rem", "pct_sin_especificar"]],
               on="codigo_ine", how="left", validate="one_to_one"))
assert len(df) == 343 and df[["x_aeqd_m", "asal_pct"]].notna().all().all()
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
# Sensibilidad (no es la definición de la tesis): denominador con todos los ocupados, es decir, suponiendo
# que ningún ocupado «sin especificar» es asalariado. Cota inferior de la tasa.
df["asal_pct_cota_inf"] = df.asalariados / df.ocupados_c4 * 100
xy = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
y = df[["NBI"]].to_numpy()

ESPEC = {"Principal (TO)": ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"],
         "Robustez (ASAL)": ["ln_viirs", "ndvi", "mndwi", "asal_pct", "ln_wc"],
         "Sensibilidad (ASAL, sin especificar en el denominador)": ["ln_viirs", "ndvi", "mndwi", "asal_pct_cota_inf",
                                                                   "ln_wc"]}
NOMBRE = {"ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "Tasa de Ocupación",
          "asal_pct": "Tasa de asalarización",
          "asal_pct_cota_inf": "Tasa de asalarización (cota inferior)", "ln_wc": "ln cobertura construida"}


def knn(k):
    w = KNN.from_array(xy, k=k)
    w.transform = "r"
    return w


w5 = knn(K)
modelos, filas, ajuste = {}, [], []
for esp, xv in ESPEC.items():
    X = df[xv].to_numpy()
    m = spreg.GM_Error_Het(y, X, w5, name_y="NBI", name_x=xv)
    ml = spreg.ML_Error(y, X, w5, name_y="NBI", name_x=xv)
    np.random.seed(SEMILLA)
    mi = esda.Moran(np.asarray(m.e_filtered).ravel(), w5, permutations=PERMUTACIONES)
    modelos[esp] = m
    for j, v in enumerate(["CONSTANTE"] + xv + ["λ"]):
        b, ee, (z, p) = m.betas[j, 0], m.std_err[j], m.z_stat[j]
        de = df[v].std(ddof=1) if v in df else np.nan
        filas.append({"Especificación": esp, "Variable": NOMBRE.get(v, v), "Coeficiente": b, "EE robusto": ee,
                      "z": z, "p": p, "IC 95 % inferior": b - Z2 * ee, "IC 95 % superior": b + Z2 * ee,
                      "Efecto de +1 DE (puntos de NBI)": b * de if v in xv else np.nan})
    ajuste.append({"Especificación": esp, "n": m.n, "Pseudo-R²": m.pr2, "λ (GMM)": m.betas[-1, 0],
                   # El AIC cuenta λ como parámetro (spreg 1.9.2 lo omite en ML_Error; ver 04_modelo_sem.py)
                   "AIC (ML_Error)": 2 * (ml.k + 1) - 2 * ml.logll, "log-verosimilitud (ML_Error)": ml.logll,
                   "I de Moran residuos filtrados": mi.I, "p (perm.)": mi.p_sim})
t33 = pd.DataFrame(filas)
t34 = pd.DataFrame(ajuste)

# ------------------------------------------------------------------ colinealidad
vif = []
for esp, xv in ESPEC.items():
    Xc = np.column_stack([np.ones(len(df)), df[xv].to_numpy()])
    vif += [{"Especificación": esp, "Variable": NOMBRE[v], "VIF": variance_inflation_factor(Xc, j + 1)}
            for j, v in enumerate(xv)]
t35 = pd.DataFrame(vif)
corr_vars = ["NBI", "TO", "asal_pct", "pct_cuenta_propia", "pct_familiar_sin_rem", "ln_viirs", "ln_wc", "ndvi",
             "mndwi", "pct_sin_especificar"]
t35b = df[corr_vars].corr().round(3)

# ------------------------------------------------------------------ estabilidad según k
est = []
for k in range(2, 16):
    wk = w5 if k == K else knn(k)
    mk = spreg.GM_Error_Het(y, df[ESPEC["Robustez (ASAL)"]].to_numpy(), wk)
    est.append({"k": k, **{f"{NOMBRE[v]} coef.": mk.betas[j + 1, 0] for j, v in enumerate(ESPEC["Robustez (ASAL)"])},
                **{f"{NOMBRE[v]} z": mk.z_stat[j + 1][0] for j, v in enumerate(ESPEC["Robustez (ASAL)"])},
                "λ": mk.betas[-1, 0]})
t36 = pd.DataFrame(est)

with pd.ExcelWriter(f"{out}/etapa7_tablas.xlsx", engine="openpyxl") as xw:
    t33.to_excel(xw, "T33_coeficientes_TO_vs_ASAL", index=False)
    t34.to_excel(xw, "T34_ajuste", index=False)
    t35.to_excel(xw, "T35_VIF", index=False)
    t35b.to_excel(xw, "T35b_correlaciones")
    t36.to_excel(xw, "T36_ASAL_segun_k", index=False)

pd.set_option("display.width", 250, "display.max_columns", 40, "display.float_format", lambda x: f"{x:,.4f}")
print("== T33 ==\n", t33.to_string(index=False))
print("\n== T34 ==\n", t34.to_string(index=False))
print("\n== T35 VIF ==\n", t35.to_string(index=False))
print("\n== T35b correlaciones ==\n", t35b.to_string())
zc = [c for c in t36 if c.endswith(" z")]
print("\n== T36 (z según k) ==\n", t36[["k"] + zc].to_string(index=False))

# ------------------------------------------------------------------ figura 22
VARS = ["ln_viirs", "ndvi", "mndwi", "LAB", "ln_wc"]
ETQ = {"ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "LAB": "Variable laboral\n(TO o ASAL)",
       "ln_wc": "ln cobertura\nconstruida"}
COL = {"Principal (TO)": "#2f6f9f", "Robustez (ASAL)": "#c2662d"}
fig, ax = plt.subplots(figsize=(7.8, 4.6))
ypos = np.arange(len(VARS))[::-1]
for desp, esp in ((0.14, "Principal (TO)"), (-0.14, "Robustez (ASAL)")):  # la sensibilidad va solo en tablas
    sub = t33[t33["Especificación"] == esp].set_index("Variable")
    for yy, v in zip(ypos, VARS):
        nom = NOMBRE["TO" if esp.startswith("Principal") else "asal_pct"] if v == "LAB" else NOMBRE[v]
        r = sub.loc[nom]
        de = df["TO" if (v == "LAB" and esp.startswith("Principal")) else "asal_pct" if v == "LAB" else v].std(ddof=1)
        lo, hi = r["IC 95 % inferior"] * de, r["IC 95 % superior"] * de
        ax.plot([lo, hi], [yy + desp] * 2, color=COL[esp], linewidth=2, solid_capstyle="round", zorder=2)
        ax.scatter(r["Coeficiente"] * de, yy + desp, s=52, color=COL[esp], edgecolor="white", linewidth=2, zorder=3)
ax.axvline(0, color="#444444", linewidth=0.8, zorder=1)
ax.set_yticks(ypos)
ax.set_yticklabels([ETQ[v] for v in VARS], fontsize=8.5, color=TINTA)
ax.set_xlabel("Efecto sobre el NBI de un aumento de 1 desviación estándar (puntos porcentuales)")
ax.xaxis.set_major_formatter(coma)
ax.grid(axis="x", color="#e6e6e6", linewidth=0.6, zorder=0)
ax.legend(handles=[Line2D([], [], marker="o", color=COL[e], markeredgecolor="white", markersize=7, linewidth=2,
                          label=("Modelo principal: Tasa de Ocupación" if e.startswith("Principal")
                                 else "Robustez: tasa de asalarización")) for e in COL],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=8)
fig.text(0.01, 0.015, "SEM por GMM robusto a heterocedasticidad; matriz k-NN, k = 5; n = 343. Punto: efecto de +1 DE; "
         "barra: IC 95 %.\nLa fila «Variable laboral» compara variables distintas: TO (+1 DE = 6,2 puntos) "
         "y ASAL (+1 DE = 12,3 puntos).", fontsize=6.6, color=GRIS, linespacing=1.4)
fig.subplots_adjust(left=0.17, right=0.98, top=0.9, bottom=0.2)
fig.savefig(f"{out}/fig22_comparacion_TO_ASAL.png", dpi=300, facecolor="white")
plt.close(fig)
print("\nFigura guardada.")
