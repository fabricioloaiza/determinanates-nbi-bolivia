# -*- coding: utf-8 -*-
"""
04_modelo_sem.py  -  Etapa 4: modelo de error espacial (SEM) con matriz k-NN

Uso:
    python 04_modelo_sem.py <base_analisis_343.csv> <centroides_municipios.csv>
                            <municipios_simplificado.geojson> <carpeta_salida>

Modelo:  NBI = Xβ + u,   u = λWu + ε
         X = [1, ln VIIRS, NDVI, MNDWI, TO, ln WorldCover]  (especificación aprobada)

Decisiones aprobadas (13/11/2026):
    - SEM elegido por las pruebas LM de la Etapa 3.
    - Estimador principal: GMM robusto a heterocedasticidad (spreg.GM_Error_Het; Arraiz et al., 2010).
    - Comparación: GMM homocedástico (spreg.GM_Error), el que usa Peñafiel (2026).
    - Máxima verosimilitud (spreg.ML_Error) solo para obtener log-verosimilitud y AIC.
    - Sensibilidad k = 2 a 15 con pseudo-R² y AIC; I de Moran de los residuos filtrados.

El script NO elige k por su cuenta: identifica el k que maximiza el pseudo-R² (criterio de
Peñafiel) y el que minimiza el AIC, y estima el modelo final con ambos para que la decisión
quede documentada.

Salidas: etapa4_tablas.xlsx y fig15 a fig19 (una imagen por archivo; fig17 también combinada).
"""
import sys
import warnings

import esda
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import spreg
import statsmodels.api as sm
from libpysal.weights import KNN
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from scipy import stats

warnings.filterwarnings("ignore")
base_csv, cent_csv, geojson, out = sys.argv[1:5]
out = out.rstrip("/")

SEMILLA, PERMUTACIONES, K_RANGO = 20261113, 9999, range(2, 16)
CRS_AEQD = "+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs"
TINTA, GRIS, AZUL, NARANJA = "#222222", "#6b6b6b", "#3b6ea5", "#d95f02"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})


def es(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))

# ------------------------------------------------------------------ datos
df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
XVARS = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
NOMBRES = ["Constante", "ln VIIRS (media anual)", "NDVI", "MNDWI", "Tasa de ocupación",
           "ln cobertura construida (WorldCover)"]
CORTO = {"ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "Tasa de ocupación",
         "ln_wc": "ln cobertura construida"}
y = df[["NBI"]].to_numpy()
X = df[XVARS].to_numpy()
n = len(y)
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()

# MCO de referencia (Etapa 3)
ols = sm.OLS(df.NBI, sm.add_constant(df[XVARS])).fit()
ols_hc1 = ols.get_robustcov_results(cov_type="HC1")


def matriz_knn(k):
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    return w


def moran_perm(e, w):
    np.random.seed(SEMILLA)
    mi = esda.Moran(np.asarray(e).ravel(), w, permutations=PERMUTACIONES)
    return mi.I, mi.p_sim


# ------------------------------------------------------------------ 1. sensibilidad k = 2 a 15
modelos = {}
filas, coefs = [], []
for k in K_RANGO:
    w = matriz_knn(k)
    het = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=XVARS)
    gm = spreg.GM_Error(y, X, w, name_y="NBI", name_x=XVARS)
    ml = spreg.ML_Error(y, X, w, name_y="NBI", name_x=XVARS)
    lag = spreg.ML_Lag(y, X, w, name_y="NBI", name_x=XVARS)
    modelos[k] = dict(w=w, het=het, gm=gm, ml=ml, lag=lag)
    I_het, p_het = moran_perm(het.e_filtered, w)
    I_ml, p_ml = moran_perm(ml.e_filtered, w)
    I_ols, p_ols = moran_perm(ols.resid, w)
    lr = 2 * (ml.logll - ols.llf)
    # Corrección (18/11/2026): en spreg 1.9.2, ML_Lag suma ρ al número de parámetros del AIC
    # (self.k += 1), pero ML_Error no suma λ. Para comparar SEM con SAR y con MCO en igualdad
    # de condiciones, el AIC del SEM se calcula contando λ: AIC = 2(k + 1) − 2 ln L.
    aic_sem = 2 * (ml.k + 1) - 2 * ml.logll
    assert abs((aic_sem - 2) - ml.aic) < 1e-8
    bic_sem = (ml.k + 1) * np.log(n) - 2 * ml.logll
    filas.append({
        "k": k,
        "Pseudo-R² GM_Error_Het": het.pr2, "Pseudo-R² GM_Error": gm.pr2, "Pseudo-R² ML_Error": ml.pr2,
        "AIC ML_Error (SEM)": aic_sem, "BIC ML_Error (SEM)": bic_sem, "Log-verosimilitud SEM": ml.logll,
        "AIC ML_Lag (SAR)": lag.aic, "AIC SEM − AIC SAR": aic_sem - lag.aic,
        "λ GM_Error_Het": het.betas[-1, 0], "EE λ (Het)": het.std_err[-1], "p λ (Het)": het.z_stat[-1][1],
        "λ GM_Error": gm.betas[-1, 0], "λ ML_Error": ml.lam, "p λ (ML)": ml.z_stat[-1][1],
        "LR SEM frente a MCO": lr, "p LR": stats.chi2.sf(lr, 1),
        "I de Moran residuos MCO": I_ols,
        "I de Moran residuos filtrados (Het)": I_het, "p (perm.) residuos filtrados (Het)": p_het,
        "I de Moran residuos filtrados (ML)": I_ml, "p (perm.) residuos filtrados (ML)": p_ml,
    })
    for j, v in enumerate(["const"] + XVARS):
        coefs.append({"k": k, "Variable": NOMBRES[j], "var": v, "Coeficiente": het.betas[j, 0],
                      "EE (Het)": het.std_err[j], "z": het.z_stat[j][0], "p": het.z_stat[j][1],
                      "IC 95 % inf.": het.betas[j, 0] - 1.96 * het.std_err[j],
                      "IC 95 % sup.": het.betas[j, 0] + 1.96 * het.std_err[j]})
t19 = pd.DataFrame(filas)
t19["ΔAIC respecto del mínimo"] = t19["AIC ML_Error (SEM)"] - t19["AIC ML_Error (SEM)"].min()
t20 = pd.DataFrame(coefs)

K_PR2 = int(t19.k[t19["Pseudo-R² GM_Error_Het"].idxmax()])
K_PR2_GM = int(t19.k[t19["Pseudo-R² GM_Error"].idxmax()])
K_AIC = int(t19.k[t19["AIC ML_Error (SEM)"].idxmin()])
equivalentes = t19.k[t19["ΔAIC respecto del mínimo"] < 2].tolist()
print(f"k por pseudo-R² (Het) = {K_PR2}; por pseudo-R² (GM_Error) = {K_PR2_GM}; por AIC = {K_AIC}; "
      f"k con ΔAIC < 2: {equivalentes}")
print(f"Rango del pseudo-R² (Het): {t19['Pseudo-R² GM_Error_Het'].min():.4f}–{t19['Pseudo-R² GM_Error_Het'].max():.4f}; "
      f"R² del MCO: {ols.rsquared:.4f}")

# Verificación: el pseudo-R² de spreg es corr(y, Xβ)²
het_pr2 = modelos[K_PR2]["het"]
xb = np.column_stack([np.ones(n), X]) @ het_pr2.betas[:-1]
assert abs(np.corrcoef(y.ravel(), xb.ravel())[0, 1] ** 2 - het_pr2.pr2) < 1e-10
print("Verificado: pseudo-R² = corr(NBI, Xβ)²; no incorpora el término espacial λWu")

# ------------------------------------------------------------------ 2. modelos finales
K_FINALES = [K_PR2] if K_PR2 == K_AIC else [K_PR2, K_AIC]
filas = []
for j, v in enumerate(["const"] + XVARS):
    filas.append({"Modelo": "MCO (EE HC1)", "k": "—", "Variable": NOMBRES[j], "Coeficiente": ols.params.iloc[j],
                  "EE": ols_hc1.bse[j], "t o z": ols_hc1.tvalues[j], "p": ols_hc1.pvalues[j]})
for k in K_FINALES:
    for clave, etiqueta in [("het", "SEM GM_Error_Het (principal)"), ("gm", "SEM GM_Error (Peñafiel)"),
                            ("ml", "SEM ML_Error")]:
        mod = modelos[k][clave]
        nb = mod.betas.shape[0]
        for j in range(nb):
            se = mod.std_err[j] if j < len(mod.std_err) else np.nan
            z, p = (mod.z_stat[j] if j < len(mod.z_stat) else (np.nan, np.nan))
            filas.append({"Modelo": etiqueta, "k": k, "Variable": (NOMBRES + ["λ (error espacial)"])[j],
                          "Coeficiente": mod.betas[j, 0], "EE": se, "t o z": z, "p": p})
t21 = pd.DataFrame(filas)

ajuste = [{"Modelo": "MCO", "k": "—", "R² o pseudo-R²": ols.rsquared, "Log-verosimilitud": ols.llf, "AIC": ols.aic,
           "λ": np.nan, "I de Moran de residuos (k del modelo)": np.nan, "p (perm.)": np.nan}]
for k in K_FINALES:
    r = t19[t19.k == k].iloc[0]
    for clave, et in [("het", "SEM GM_Error_Het"), ("gm", "SEM GM_Error"), ("ml", "SEM ML_Error")]:
        mod = modelos[k][clave]
        I, p = moran_perm(mod.e_filtered, modelos[k]["w"])
        ajuste.append({"Modelo": et, "k": k, "R² o pseudo-R²": mod.pr2,
                       "Log-verosimilitud": r["Log-verosimilitud SEM"] if clave == "ml" else np.nan,
                       "AIC": r["AIC ML_Error (SEM)"] if clave == "ml" else np.nan, "λ": mod.betas[-1, 0],
                       "I de Moran de residuos (k del modelo)": I, "p (perm.)": p})
    ajuste[-3]["I de Moran de residuos MCO (mismo k)"] = r["I de Moran residuos MCO"]
t22 = pd.DataFrame(ajuste)

# Estabilidad de los coeficientes a lo largo de k (GM_Error_Het)
est = []
for v, nom in zip(XVARS, NOMBRES[1:]):
    s = t20[t20["var"] == v]
    est.append({"Variable": nom, "Mínimo": s.Coeficiente.min(), "Máximo": s.Coeficiente.max(),
                "k con p < 0,05": int((s.p < 0.05).sum()), "de": len(s),
                "k donde no es significativa": ", ".join(str(k) for k in s.k[s.p >= 0.05]) or "—",
                "Coeficiente MCO": ols.params[v]})
t23 = pd.DataFrame(est)

with pd.ExcelWriter(f"{out}/etapa4_tablas.xlsx", engine="openpyxl") as xw:
    t19.to_excel(xw, "T19_sensibilidad_k", index=False)
    t20.drop(columns="var").to_excel(xw, "T20_coeficientes_por_k", index=False)
    t21.to_excel(xw, "T21_modelos_finales", index=False)
    t22.to_excel(xw, "T22_ajuste_finales", index=False)
    t23.to_excel(xw, "T23_estabilidad_coef", index=False)

pd.set_option("display.width", 260, "display.max_columns", 40, "display.float_format", lambda x: f"{x:,.4f}")
print("\n== T19 ==\n", t19[["k", "Pseudo-R² GM_Error_Het", "Pseudo-R² GM_Error", "AIC ML_Error (SEM)",
                            "ΔAIC respecto del mínimo", "AIC ML_Lag (SAR)", "AIC SEM − AIC SAR", "λ GM_Error_Het",
                            "p λ (Het)", "LR SEM frente a MCO", "I de Moran residuos MCO",
                            "I de Moran residuos filtrados (Het)", "p (perm.) residuos filtrados (Het)"]].to_string(index=False))
print("\n== T21 ==\n", t21.to_string(index=False))
print("\n== T22 ==\n", t22.to_string(index=False))
print("\n== T23 ==\n", t23.to_string(index=False))

# ------------------------------------------------------------------ figuras


def guardar(fig, archivo):
    fig.tight_layout()
    fig.savefig(f"{out}/{archivo}", dpi=300, facecolor="white")
    plt.close(fig)


def marcar_k(ax):
    ax.axvline(K_PR2, color=GRIS, linewidth=0.8, linestyle=":")
    if K_AIC != K_PR2:
        ax.axvline(K_AIC, color=GRIS, linewidth=0.8, linestyle=":")


# Fig 15: pseudo-R² según k
fig, ax = plt.subplots(figsize=(5.6, 3.6))
ax.plot(t19.k, t19["Pseudo-R² GM_Error_Het"], color=AZUL, marker="o", markersize=4.5, linewidth=2)
ax.axhline(ols.rsquared, color=GRIS, linewidth=0.9, linestyle="--")
ax.text(15, ols.rsquared + 0.0006, f"R² del MCO = {es(ols.rsquared, 4)}", ha="right", va="bottom", fontsize=7.5, color=GRIS)
fila = t19[t19.k == K_PR2].iloc[0]
ax.annotate(f"Máximo: k = {K_PR2} ({es(fila['Pseudo-R² GM_Error_Het'], 4)})", (K_PR2, fila["Pseudo-R² GM_Error_Het"]),
            xytext=(K_PR2 + 1.5, fila["Pseudo-R² GM_Error_Het"] - 0.0035), fontsize=8, color=TINTA,
            arrowprops=dict(arrowstyle="-", color=GRIS, linewidth=0.8))
ax.set_xticks(list(K_RANGO))
ax.set_xlabel("Número de vecinos más cercanos (k)")
ax.set_ylabel("Pseudo-R² del SEM (GM_Error_Het)")
ax.set_ylim(0.600, 0.620)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.3f}".replace(".", ",")))
ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig15_pseudo_r2_segun_k.png")

# Fig 16: AIC según k (SEM y SAR por máxima verosimilitud)
fig, ax = plt.subplots(figsize=(5.6, 3.8))
ax.plot(t19.k, t19["AIC ML_Error (SEM)"], color=AZUL, marker="o", markersize=4.5, linewidth=2, label="SEM (ML_Error)")
ax.plot(t19.k, t19["AIC ML_Lag (SAR)"], color=NARANJA, marker="s", markersize=4.5, linewidth=1.6, linestyle="--",
        label="SAR (ML_Lag), solo comparación")
fila = t19[t19.k == K_AIC].iloc[0]
ax.annotate(f"Mínimo SEM: k = {K_AIC} ({es(fila['AIC ML_Error (SEM)'], 1)})", (K_AIC, fila["AIC ML_Error (SEM)"]),
            xytext=(K_AIC + 3, fila["AIC ML_Error (SEM)"] + 3), fontsize=8, color=TINTA,
            arrowprops=dict(arrowstyle="-", color=GRIS, linewidth=0.8))
ax.text(0.02, 0.80, f"AIC del MCO = {es(ols.aic, 1)} (fuera de escala)", transform=ax.transAxes, ha="left",
        fontsize=7.5, color=GRIS)
ax.set_xticks(list(K_RANGO))
ax.set_xlabel("Número de vecinos más cercanos (k)")
ax.set_ylabel("AIC (menor es mejor)")
ax.legend(frameon=False, fontsize=7.5, loc="upper left")
ax.yaxis.set_major_formatter(coma)
ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig16_aic_segun_k.png")

# Fig 17: coeficientes según k (GM_Error_Het) con IC 95 %, uno por variable y combinado


def panel_coef(ax, v, nom, etiquetas=True):
    s = t20[t20["var"] == v]
    ax.fill_between(s.k, s["IC 95 % inf."], s["IC 95 % sup."], color=AZUL, alpha=0.18, linewidth=0)
    ax.plot(s.k, s.Coeficiente, color=AZUL, marker="o", markersize=3.5, linewidth=1.8)
    ax.axhline(0, color=TINTA, linewidth=0.8)
    ax.axhline(ols.params[v], color=GRIS, linewidth=0.9, linestyle="--")
    marcar_k(ax)
    ax.set_title(nom, fontsize=9, loc="left", color=TINTA)
    ax.set_xticks(list(K_RANGO)[::2] if not etiquetas else list(K_RANGO))
    ax.yaxis.set_major_formatter(coma)
    ax.grid(axis="y", color="#ececec", linewidth=0.6)
    ax.set_axisbelow(True)


for letra, (v, nom) in zip("abcde", zip(XVARS, NOMBRES[1:])):
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    panel_coef(ax, v, nom)
    ax.set_xlabel("Número de vecinos más cercanos (k)")
    ax.set_ylabel("Coeficiente (GM_Error_Het)")
    ax.text(0.99, 0.03, "Banda: IC 95 %. Línea discontinua: MCO. Punteadas: k candidatos.",
            transform=ax.transAxes, ha="right", fontsize=6.8, color=GRIS)
    guardar(fig, f"fig17{letra}_coef_{v}_segun_k.png")

fig, axs = plt.subplots(2, 3, figsize=(11, 6.2))
for ax, v, nom in zip(axs.ravel(), XVARS, NOMBRES[1:]):
    panel_coef(ax, v, nom, etiquetas=False)
    ax.set_xlabel("k")
ax = axs[1, 2]
ax.set_axis_off()
ax.text(0.0, 0.9, f"Coeficientes del SEM (GM_Error_Het) según k.\nBanda: intervalo de confianza al 95 %.\n"
        f"Línea discontinua gris: coeficiente del MCO.\nLíneas punteadas: k = {K_PR2} (pseudo-R²)"
        + (f" y k = {K_AIC} (AIC)." if K_AIC != K_PR2 else "."), fontsize=8.5, color=GRIS, va="top", linespacing=1.5)
guardar(fig, "fig17_coeficientes_segun_k.png")

# Fig 18: I de Moran de residuos (MCO frente a SEM filtrados)
fig, ax = plt.subplots(figsize=(5.6, 3.6))
ax.plot(t19.k, t19["I de Moran residuos MCO"], color=GRIS, marker="s", markersize=4, linewidth=1.6, linestyle="--",
        label="Residuos del MCO")
ax.plot(t19.k, t19["I de Moran residuos filtrados (Het)"], color=AZUL, marker="o", markersize=4.5, linewidth=2,
        label="Residuos filtrados del SEM (GM_Error_Het)")
ax.axhline(0, color=TINTA, linewidth=0.8)
ax.set_xticks(list(K_RANGO))
ax.set_xlabel("Número de vecinos más cercanos (k)")
ax.set_ylabel("I de Moran (misma matriz que el modelo)")
ax.legend(frameon=False, fontsize=7.5, loc="upper right")
ax.yaxis.set_major_formatter(coma)
ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig18_moran_residuos_segun_k.png")

# Fig 19: mapa de residuos filtrados del SEM (uno por k candidato)
g0 = gpd.read_file(geojson)[["codigo_ine", "geometry"]].to_crs(CRS_AEQD)
NOMBRES_DEP = {"01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
               "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando"}
CORTES = [-2, -1, 1, 2]
COLS = ["#2166ac", "#92c5de", "#e6e6e6", "#f4a582", "#b2182b"]
ROT = ["Menos de −2", "−2 a −1", "−1 a 1", "1 a 2", "Más de 2"]
for k in K_FINALES:
    mod = modelos[k]["het"]
    e = np.asarray(mod.e_filtered).ravel()
    g = g0.merge(pd.DataFrame({"codigo_ine": df.codigo_ine, "rz": e / e.std()}), on="codigo_ine", how="left",
                 validate="one_to_one")
    assert len(g) == 343 and g.rz.notna().all()
    g["cl"] = np.digitize(g.rz, CORTES)
    g["dep"] = g.codigo_ine.str[:2]
    dep = g.dissolve("dep").geometry.buffer(1500).buffer(-1500)
    I, p = moran_perm(e, modelos[k]["w"])
    fig, ax = plt.subplots(figsize=(7.4, 8.3))
    g.plot(ax=ax, color=g.cl.map(dict(enumerate(COLS))), edgecolor="white", linewidth=0.2)
    dep.boundary.plot(ax=ax, color="#333333", linewidth=0.7)
    for cod, geom in dep.items():
        pt = geom.representative_point()
        ax.annotate(NOMBRES_DEP[cod], (pt.x, pt.y), ha="center", va="center", fontsize=8.5, color=TINTA,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
    ax.legend(handles=[Patch(facecolor=c, edgecolor="#999999", linewidth=0.4,
                             label=f"{r}  (n = {int((g.cl == i).sum())})") for i, (c, r) in enumerate(zip(COLS, ROT))],
              title=f"Residuos filtrados del SEM, k = {k}\n(desviaciones estándar)", loc="upper right",
              bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=8.5, title_fontsize=9, alignment="left")
    x0, y0, x1, y1 = g.total_bounds
    xb, yb, km = x0 + 0.03 * (x1 - x0), y0 + 0.02 * (y1 - y0), 300
    for i, c in enumerate(["#333333", "#ffffff", "#333333"]):
        ax.add_patch(plt.Rectangle((xb + i * km * 1e3 / 3, yb), km * 1e3 / 3, 9e3, facecolor=c,
                                   edgecolor="#333333", linewidth=0.5))
    for i in range(4):
        ax.text(xb + i * km * 1e3 / 3 - (14e3 if i == 3 else 0), yb + 16e3,
                f"{int(i * km / 3)}" + (" km" if i == 3 else ""), ha="center" if i < 3 else "left",
                va="bottom", fontsize=7.5, color=TINTA)
    xn, yn = x0 + 0.05 * (x1 - x0), y0 + 0.17 * (y1 - y0)
    ax.annotate("N", xy=(xn, yn + 75e3), xytext=(xn, yn), ha="center", va="center", fontsize=9, color=TINTA,
                arrowprops=dict(arrowstyle="-|>", color="#333333", linewidth=1))
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.text(0.5, 0.012,
             f"Residuo filtrado ε = u − λWu del SEM estimado por GM_Error_Het (λ = {es(mod.betas[-1, 0], 3)}). "
             f"I de Moran de estos residuos = {es(I, 3)} (p perm. = {es(p, 4)}).\n"
             "Proyección azimutal equidistante centrada en Bolivia (lat −16,5°, lon −64,5°). "
             "Límites municipales: Lab TecnoSocial (2026), CPV-2024, simplificados a 700 m.",
             ha="center", fontsize=6.5, color=GRIS, linespacing=1.4)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.045)
    fig.savefig(f"{out}/fig19_mapa_residuos_sem_k{k}.png", dpi=300, facecolor="white")
    plt.close(fig)
print("\nFiguras guardadas.")
