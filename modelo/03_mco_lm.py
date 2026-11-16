# -*- coding: utf-8 -*-
"""
03_mco_lm.py  -  Etapa 3: MCO con errores HC1, diagnósticos y pruebas LM

Uso:
    python 03_mco_lm.py <base_analisis_343.csv> <centroides_municipios.csv>
                        <municipios_simplificado.geojson> <carpeta_salida>

Modelo aprobado:  NBI = b0 + b1·ln(viirs_media_anual) + b2·ndvi + b3·mndwi + b4·TO + b5·ln(wc_pct) + u

Qué hace:
    1. MCO con errores estándar clásicos y robustos HC1 (statsmodels, cruzado con spreg).
    2. Diagnósticos: multicolinealidad (VIF, número de condición), normalidad (Jarque-Bera,
       Shapiro-Wilk), heterocedasticidad (Breusch-Pagan, Koenker-Bassett, White), forma
       funcional (RESET) e influencia (apalancamiento, Cook, DFBETAS).
    3. Sensibilidad del coeficiente de VIIRS a los municipios más urbanos y a la presencia
       de la cobertura construida (colinealidad detectada en la Etapa 1). Solo diagnóstico:
       no cambia la especificación.
    4. Dependencia espacial: I de Moran de los residuos y pruebas LM-error, LM-lag, sus
       versiones robustas y SARMA, con la matriz k-NN del modelo final (k = 5) y sensibilidad
       para k = 2 a 15. En la primera corrida (13/11/2026) se usó k = 6, el del LISA, porque k aún
       no estaba elegido; desde el 15/11/2026 se reporta k = 5 (la decisión es SEM con todo k).

Salidas: etapa3_tablas.xlsx y fig9 a fig14 (una imagen por figura).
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
from spreg.diagnostics_sp import LMtests, MoranRes
from statsmodels.stats.diagnostic import het_breuschpagan, het_white, linear_reset
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera

warnings.filterwarnings("ignore")
base_csv, cent_csv, geojson, out = sys.argv[1:5]
out = out.rstrip("/")

SEMILLA, PERMUTACIONES, K_BASE, K_RANGO = 20261113, 9999, 5, range(2, 16)  # K_BASE: k del modelo final
CRS_AEQD = "+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs"
TINTA, GRIS, AZUL = "#222222", "#6b6b6b", "#3b6ea5"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})


def es(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))

# ------------------------------------------------------------------ datos
df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
XVARS = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
ETIQ = {"const": "Constante", "ln_viirs": "ln VIIRS (media anual)", "ndvi": "NDVI", "mndwi": "MNDWI",
        "TO": "Tasa de ocupación", "ln_wc": "ln cobertura construida (WorldCover)"}
nombre = df["Municipio/TIOC"].str.replace(r"\s*\(.*\)", "", regex=True)
y = df.NBI
X = sm.add_constant(df[XVARS])
n, kpar = X.shape
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()

# ------------------------------------------------------------------ 1. MCO
m = sm.OLS(y, X).fit()                      # errores clásicos
mr = m.get_robustcov_results(cov_type="HC1")  # mismos coeficientes, errores HC1
ic = mr.conf_int()
beta_est = m.params * X.std(ddof=1) / y.std(ddof=1)
t11 = pd.DataFrame({"Variable": [ETIQ[v] for v in X.columns], "Coeficiente": m.params.values,
                    "EE clásico": m.bse.values, "EE HC1": mr.bse, "t (HC1)": mr.tvalues, "p (HC1)": mr.pvalues,
                    "IC 95 % inf. (HC1)": ic[:, 0], "IC 95 % sup. (HC1)": ic[:, 1],
                    "p (clásico)": m.pvalues.values, "Beta estandarizado": beta_est.values})
t11.loc[0, "Beta estandarizado"] = np.nan
wald = mr.wald_test(np.eye(kpar)[1:], use_f=True, scalar=True)
t12 = pd.DataFrame({"Estadístico": ["n", "R²", "R² ajustado", "F clásico (5, 337)", "p de F clásico",
                                    "F robusto HC1 (Wald)", "p de F robusto", "Error estándar de la regresión",
                                    "Log-verosimilitud", "AIC", "BIC"],
                    "Valor": [n, m.rsquared, m.rsquared_adj, m.fvalue, m.f_pvalue, float(wald.statistic),
                              float(wald.pvalue), np.sqrt(m.scale), m.llf, m.aic, m.bic]})

# Cruce con spreg (misma estimación; 'white' con sig2n_k=True equivale a HC1)
ya, Xa = y.to_numpy().reshape(-1, 1), df[XVARS].to_numpy()
ols_sp = spreg.OLS(ya, Xa, robust="white", sig2n_k=True, nonspat_diag=True, name_y="NBI", name_x=XVARS)
assert np.allclose(ols_sp.betas.ravel(), m.params.values, atol=1e-8)
assert np.allclose(np.sqrt(np.diag(ols_sp.vm)), mr.bse, rtol=1e-8)
ols_cl = spreg.OLS(ya, Xa, nonspat_diag=True, name_y="NBI", name_x=XVARS)   # errores clásicos: base de las LM
print("Cruce statsmodels–spreg: coeficientes y EE HC1 coinciden")

# ------------------------------------------------------------------ 2. diagnósticos
res = m.resid.to_numpy()
vif = [variance_inflation_factor(X.values, i) for i in range(1, kpar)]
t13 = pd.DataFrame({"Variable": [ETIQ[v] for v in XVARS], "VIF": vif, "Tolerancia": 1 / np.array(vif)})
jb, jb_p, asim, curt = jarque_bera(res)
sw, sw_p = stats.shapiro(res)
bp, bp_p, _, _ = het_breuschpagan(res, X, robust=False)
kb, kb_p, _, _ = het_breuschpagan(res, X, robust=True)
wh, wh_p, _, _ = het_white(res, X)
reset = linear_reset(m, power=3, use_f=True)
reset_r = linear_reset(m, power=3, use_f=True, cov_type="HC1")
t14 = pd.DataFrame([
    ("Multicolinealidad", "VIF máximo", max(vif), np.nan, "VIF < 5: sin problema grave"),
    ("Multicolinealidad", "Número de condición (spreg)", ols_cl.mulColli, np.nan, "> 30: colinealidad preocupante"),
    ("Normalidad de residuos", "Jarque-Bera", jb, jb_p, "H0: residuos normales"),
    ("Normalidad de residuos", "Shapiro-Wilk", sw, sw_p, "H0: residuos normales"),
    ("Normalidad de residuos", "Asimetría de los residuos", asim, np.nan, ""),
    ("Normalidad de residuos", "Curtosis de los residuos (normal = 3)", curt, np.nan, ""),
    ("Heterocedasticidad", "Breusch-Pagan", bp, bp_p, "H0: varianza constante"),
    ("Heterocedasticidad", "Koenker-Bassett (BP estudentizado)", kb, kb_p, "H0: varianza constante"),
    ("Heterocedasticidad", "White", wh, wh_p, "H0: varianza constante"),
    ("Forma funcional", "RESET de Ramsey (potencias 2 y 3), F clásico", float(reset.statistic), float(reset.pvalue),
     "H0: forma lineal correcta"),
    ("Forma funcional", "RESET de Ramsey (potencias 2 y 3), F con HC1", float(reset_r.statistic),
     float(reset_r.pvalue), "H0: forma lineal correcta"),
], columns=["Bloque", "Prueba", "Estadístico", "p", "Lectura"])

# Exploración de la no linealidad que detecta el RESET (solo diagnóstico; no cambia la especificación)
filas = []
for v in XVARS:
    Xc = X.copy()
    Xc[f"{v}_c2"] = (df[v] - df[v].mean()) ** 2
    mc = sm.OLS(y, Xc).fit()
    mch = mc.get_robustcov_results(cov_type="HC1")
    filas.append({"Término añadido": f"({ETIQ[v]})², centrado", "Coeficiente": mc.params.iloc[-1],
                  "t (HC1)": mch.tvalues[-1], "p (HC1)": mch.pvalues[-1], "R² ajustado": mc.rsquared_adj,
                  "p del RESET tras añadirlo (HC1)": float(linear_reset(mc, power=3, use_f=True, cov_type="HC1").pvalue)})
t14b = pd.DataFrame(filas)
fuera = pd.DataFrame({"Municipio/TIOC": df["Municipio/TIOC"], "NBI": y, "NBI ajustado": m.fittedvalues})
fuera = fuera[(fuera["NBI ajustado"] < 0) | (fuera["NBI ajustado"] > 100)]

# Influencia
inf = m.get_influence()
cook, lev, rstud = inf.cooks_distance[0], inf.hat_matrix_diag, inf.resid_studentized_external
dfb = pd.DataFrame(inf.dfbetas, columns=X.columns)
U_COOK, U_LEV, U_DFB = 4 / n, 2 * kpar / n, 2 / np.sqrt(n)
t15 = pd.DataFrame({"codigo_ine": df.codigo_ine, "Departamento": df.Departamento, "Municipio/TIOC": df["Municipio/TIOC"],
                    "NBI": y, "NBI ajustado": m.fittedvalues, "Residuo": res, "Residuo estudentizado": rstud,
                    "Apalancamiento": lev, "Distancia de Cook": cook})
for v in XVARS:
    t15[f"DFBETAS {v}"] = dfb[v]
t15 = t15.sort_values("Distancia de Cook", ascending=False)
t15b = pd.DataFrame({"Criterio": [f"Distancia de Cook > 4/n ({U_COOK:.4f})", f"Apalancamiento > 2k/n ({U_LEV:.4f})",
                                  "|Residuo estudentizado| > 2", "|Residuo estudentizado| > 3"]
                     + [f"|DFBETAS {v}| > 2/√n ({U_DFB:.3f})" for v in XVARS],
                     "Municipios": [int((cook > U_COOK).sum()), int((lev > U_LEV).sum()),
                                    int((np.abs(rstud) > 2).sum()), int((np.abs(rstud) > 3).sum())]
                     + [int((dfb[v].abs() > U_DFB).sum()) for v in XVARS]})

# ------------------------------------------------------------------ 3. sensibilidad del coeficiente de VIIRS


def ajuste(mascara, variables, etiqueta):
    mm = sm.OLS(y[mascara], sm.add_constant(df.loc[mascara, variables])).fit(cov_type="HC1")
    fila = {"Especificación": etiqueta, "n": int(mascara.sum()), "R²": mm.rsquared}
    for v in XVARS:
        fila[f"{v}: coef."] = mm.params.get(v, np.nan)
        fila[f"{v}: t (HC1)"] = mm.tvalues.get(v, np.nan)
    return fila


todos = pd.Series(True, index=df.index)
orden_viirs = df.viirs_media_anual.rank(ascending=False)
orden_cook = pd.Series(cook, index=df.index).rank(ascending=False)
filas = [ajuste(todos, XVARS, "Modelo aprobado (343 municipios)"),
         ajuste(todos, [v for v in XVARS if v != "ln_wc"], "Sin cobertura construida"),
         ajuste(todos, [v for v in XVARS if v != "ln_viirs"], "Sin VIIRS")]
for q in (5, 10, 20):
    filas.append(ajuste(orden_viirs > q, XVARS, f"Sin los {q} municipios con más VIIRS"))
filas.append(ajuste(df.codigo_ine != "040903", XVARS, "Sin Uru Chipaya (mayor distancia de Cook)"))
filas.append(ajuste(orden_cook > 10, XVARS, "Sin los 10 municipios con mayor distancia de Cook"))
t16 = pd.DataFrame(filas)

# ------------------------------------------------------------------ 4. dependencia espacial


def matriz_knn(k):
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    return w


def pruebas(k):
    w = matriz_knn(k)
    lm = LMtests(ols_cl, w)
    mi = MoranRes(ols_cl, w, z=True)
    np.random.seed(SEMILLA)
    mp = esda.Moran(res, w, permutations=PERMUTACIONES)
    return {"k": k, "I de Moran de residuos": mi.I, "z (residuos de MCO)": mi.zI, "p (residuos de MCO)": mi.p_norm,
            "p (permutaciones, referencial)": mp.p_sim,
            "LM-error": lm.lme[0], "p LM-error": lm.lme[1], "LM-lag": lm.lml[0], "p LM-lag": lm.lml[1],
            "LM-error robusta": lm.rlme[0], "p LM-error robusta": lm.rlme[1],
            "LM-lag robusta": lm.rlml[0], "p LM-lag robusta": lm.rlml[1],
            "SARMA": lm.sarma[0], "p SARMA": lm.sarma[1],
            "LM-WX (SLX)": lm.lmwx[0], "p LM-WX": lm.lmwx[1],
            "LM conjunta SDM": lm.lmspdurbin[0], "p LM conjunta SDM": lm.lmspdurbin[1]}


def decision(f, alfa=0.05):
    e, l = f["p LM-error"] < alfa, f["p LM-lag"] < alfa
    if not e and not l:
        return "MCO (sin dependencia)"
    if e and not l:
        return "SEM"
    if l and not e:
        return "SAR"
    re_, rl = f["p LM-error robusta"] < alfa, f["p LM-lag robusta"] < alfa
    if re_ and not rl:
        return "SEM"
    if rl and not re_:
        return "SAR"
    if re_ and rl:
        return "Ambas robustas significativas; mayor: " + ("SEM" if f["LM-error robusta"] > f["LM-lag robusta"] else "SAR")
    return "Ninguna robusta significativa"


t18 = pd.DataFrame([pruebas(k) for k in K_RANGO])
t18["Decisión (regla de Anselin, 5 %)"] = t18.apply(decision, axis=1)
b = t18[t18.k == K_BASE].iloc[0]
t17 = pd.DataFrame([
    ("I de Moran de los residuos", b["I de Moran de residuos"], np.nan, b["p (residuos de MCO)"],
     f"z = {b['z (residuos de MCO)']:.2f}; inferencia para residuos de MCO (Cliff-Ord)"),
    ("LM-error", b["LM-error"], 1, b["p LM-error"], "H0: sin autocorrelación en el error"),
    ("LM-lag", b["LM-lag"], 1, b["p LM-lag"], "H0: sin rezago espacial del NBI"),
    ("LM-error robusta", b["LM-error robusta"], 1, b["p LM-error robusta"], "Robusta a un rezago omitido"),
    ("LM-lag robusta", b["LM-lag robusta"], 1, b["p LM-lag robusta"], "Robusta a un error autocorrelacionado omitido"),
    ("SARMA (conjunta)", b["SARMA"], 2, b["p SARMA"], "H0: sin rezago ni error espacial"),
], columns=["Prueba", "Estadístico", "gl", "p", "Nota"])

with pd.ExcelWriter(f"{out}/etapa3_tablas.xlsx", engine="openpyxl") as xw:
    t11.to_excel(xw, "T11_MCO_coeficientes", index=False)
    t12.to_excel(xw, "T12_MCO_ajuste", index=False)
    t13.to_excel(xw, "T13_VIF", index=False)
    t14.to_excel(xw, "T14_diagnosticos", index=False)
    t14b.to_excel(xw, "T14b_no_linealidad", index=False)
    t15.to_excel(xw, "T15_influencia_municipios", index=False)
    t15b.to_excel(xw, "T15b_influencia_resumen", index=False)
    t16.to_excel(xw, "T16_sensibilidad_VIIRS", index=False)
    t17.to_excel(xw, f"T17_LM_k{K_BASE}", index=False)
    t18.to_excel(xw, "T18_LM_por_k", index=False)

pd.set_option("display.width", 260, "display.max_columns", 40, "display.float_format", lambda x: f"{x:,.4f}")
for tit, t in [("T11", t11), ("T12", t12), ("T13", t13), ("T14", t14), ("T15b", t15b), ("T16", t16), ("T17", t17)]:
    print(f"\n== {tit} ==\n", t.to_string(index=False))
print("\n== T14b ==\n", t14b.to_string(index=False), "\nAjustados fuera de 0–100:\n", fuera.to_string(index=False))
print("\n== T15 (10 primeros por Cook) ==\n", t15.head(10).drop(columns=["codigo_ine"]).to_string(index=False))
top_dfb = t15.reindex(t15["DFBETAS ln_viirs"].abs().sort_values(ascending=False).index).head(10)
print("\n== Mayores |DFBETAS| de ln_viirs ==\n",
      top_dfb[["Municipio/TIOC", "Departamento", "NBI", "Residuo", "Apalancamiento", "DFBETAS ln_viirs",
               "DFBETAS ln_wc"]].to_string(index=False))
print("\n== T18 ==\n", t18.drop(columns=["LM-WX (SLX)", "p LM-WX", "LM conjunta SDM", "p LM conjunta SDM"]).to_string(index=False))
print("\n== complementarias k base ==", {c: round(float(b[c]), 4) for c in ["LM-WX (SLX)", "p LM-WX", "LM conjunta SDM", "p LM conjunta SDM"]})

# ------------------------------------------------------------------ figuras (una por archivo)
ajust = m.fittedvalues.to_numpy()
idx_cook = np.argsort(cook)[::-1]


def guardar(fig, archivo):
    fig.tight_layout()
    fig.savefig(f"{out}/{archivo}", dpi=300, facecolor="white")
    plt.close(fig)


# Fig 9: residuos frente a ajustados
fig, ax = plt.subplots(figsize=(5.4, 4.0))
ax.scatter(ajust, res, s=12, color=AZUL, alpha=0.55, edgecolor="none")
ax.axhline(0, color=TINTA, linewidth=1)
suav = sm.nonparametric.lowess(res, ajust, frac=0.5)
ax.plot(suav[:, 0], suav[:, 1], color="#b2182b", linewidth=1.4, label="Tendencia local (lowess)")
for i in idx_cook[:4]:
    ax.annotate(nombre[i], (ajust[i], res[i]), xytext=(5, 4), textcoords="offset points", fontsize=7, color=GRIS)
ax.set_xlabel("NBI ajustado por MCO (%)")
ax.set_ylabel("Residuo (puntos porcentuales)")
ax.legend(frameon=False, fontsize=7.5, loc="lower left")
ax.grid(color="#ececec", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig9_residuos_vs_ajustados.png")

# Fig 10: gráfico Q-Q
fig, ax = plt.subplots(figsize=(4.6, 4.2))
(osm, osr), (pend, inter, _) = stats.probplot(res / np.sqrt(m.scale), dist="norm")
ax.scatter(osm, osr, s=12, color=AZUL, alpha=0.6, edgecolor="none")
ax.plot(osm, osm, color=TINTA, linewidth=1)
ax.set_xlabel("Cuantiles teóricos de la normal")
ax.set_ylabel("Residuos estandarizados ordenados")
ax.text(0.03, 0.97, f"Jarque-Bera = {es(jb)} (p = {es(jb_p, 3)})\nShapiro-Wilk = {es(sw, 3)} (p = {es(sw_p, 3)})",
        transform=ax.transAxes, va="top", fontsize=8, color=GRIS)
ax.xaxis.set_major_formatter(coma)
ax.yaxis.set_major_formatter(coma)
ax.grid(color="#ececec", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig10_qq_residuos.png")

# Fig 11: influencia (apalancamiento, residuo estudentizado, Cook)
fig, ax = plt.subplots(figsize=(5.8, 4.2))
ax.scatter(lev, rstud, s=8 + 900 * cook, color=AZUL, alpha=0.5, edgecolor="white", linewidth=0.4)
ax.axhline(0, color=GRIS, linewidth=0.7)
for yy in (-2, 2):
    ax.axhline(yy, color=GRIS, linewidth=0.7, linestyle="--")
ax.axvline(U_LEV, color=GRIS, linewidth=0.7, linestyle="--")
for i in idx_cook[:8]:
    ax.annotate(nombre[i], (lev[i], rstud[i]), xytext=(5, 3), textcoords="offset points", fontsize=7, color=TINTA)
ax.set_xlabel("Apalancamiento (diagonal de la matriz sombrero)")
ax.set_ylabel("Residuo estudentizado")
ax.text(0.99, 0.98, f"Tamaño del punto: distancia de Cook.\nLíneas punteadas: ±2 y 2k/n = {es(U_LEV, 3)}",
        transform=ax.transAxes, ha="right", va="top", fontsize=7, color=GRIS)
ax.xaxis.set_major_formatter(coma)
guardar(fig, "fig11_influencia.png")

# Fig 12: DFBETAS de ln VIIRS
ordv = dfb["ln_viirs"].abs().sort_values(ascending=False).index[:15][::-1]
fig, ax = plt.subplots(figsize=(5.6, 4.4))
ax.barh([nombre[i] for i in ordv], dfb.loc[ordv, "ln_viirs"], color=AZUL, height=0.65)
for xx in (-U_DFB, U_DFB):
    ax.axvline(xx, color=GRIS, linewidth=0.8, linestyle="--")
ax.axvline(0, color=TINTA, linewidth=0.8)
ax.set_xlabel("DFBETAS del coeficiente de ln VIIRS")
ax.text(0.99, 0.02, f"Líneas punteadas: ±2/√n = ±{es(U_DFB, 3)}", transform=ax.transAxes, ha="right",
        fontsize=7, color=GRIS)
ax.tick_params(axis="y", labelsize=7.5, colors=TINTA)
ax.xaxis.set_major_formatter(coma)
guardar(fig, "fig12_dfbetas_viirs.png")

# Fig 13: pruebas LM según k
fig, ax = plt.subplots(figsize=(5.8, 3.9))
SERIES = [("LM-error", "#1b6ca8", "o", "-"), ("LM-lag", "#d95f02", "s", "-"),
          ("LM-error robusta", "#1b6ca8", "o", "--"), ("LM-lag robusta", "#d95f02", "s", "--")]
for col, color, marc, linea in SERIES:
    ax.plot(t18.k, t18[col], color=color, marker=marc, markersize=4.5, linewidth=1.8, linestyle=linea, label=col)
crit = stats.chi2.ppf(0.95, 1)
ax.axhline(crit, color=GRIS, linewidth=0.9, linestyle=":")
ax.text(15, crit * 1.07, f"Valor crítico χ²(1) al 5 % = {es(crit)}", ha="right", va="bottom", fontsize=7, color=GRIS)
ax.set_yscale("log")
ax.set_xticks(list(K_RANGO))
ax.set_xlabel("Número de vecinos más cercanos (k)")
ax.set_ylabel("Estadístico LM (escala logarítmica)")
ax.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.16))
ax.yaxis.set_major_formatter(coma)
ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
ax.set_axisbelow(True)
guardar(fig, "fig13_pruebas_lm_segun_k.png")

# Fig 14: mapa de residuos de MCO (estandarizados), paleta divergente con centro neutro
g = gpd.read_file(geojson)[["codigo_ine", "geometry"]].to_crs(CRS_AEQD)
g = g.merge(pd.DataFrame({"codigo_ine": df.codigo_ine, "rz": res / np.sqrt(m.scale)}), on="codigo_ine",
            how="left", validate="one_to_one")
assert len(g) == 343 and g.rz.notna().all()
CORTES = [-2, -1, 1, 2]
COLS = ["#2166ac", "#92c5de", "#e6e6e6", "#f4a582", "#b2182b"]
ROT = ["Menos de −2 (NBI muy por debajo de lo ajustado)", "−2 a −1", "−1 a 1", "1 a 2",
       "Más de 2 (NBI muy por encima de lo ajustado)"]
g["cl"] = np.digitize(g.rz, CORTES)
g["dep"] = g.codigo_ine.str[:2]
dep = g.dissolve("dep").geometry.buffer(1500).buffer(-1500)
NOMBRES_DEP = {"01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
               "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando"}
fig, ax = plt.subplots(figsize=(7.4, 8.3))
g.plot(ax=ax, color=g.cl.map(dict(enumerate(COLS))), edgecolor="white", linewidth=0.2)
dep.boundary.plot(ax=ax, color="#333333", linewidth=0.7)
for cod, geom in dep.items():
    p = geom.representative_point()
    ax.annotate(NOMBRES_DEP[cod], (p.x, p.y), ha="center", va="center", fontsize=8.5, color=TINTA,
                path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
ax.legend(handles=[Patch(facecolor=c, edgecolor="#999999", linewidth=0.4, label=f"{r}  (n = {int((g.cl == i).sum())})")
                   for i, (c, r) in enumerate(zip(COLS, ROT))],
          title="Residuos de MCO estandarizados\n(desviaciones estándar)", loc="upper right",
          bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=8, title_fontsize=9, alignment="left")
x0, y0, x1, y1 = g.total_bounds
xb, yb, km = x0 + 0.03 * (x1 - x0), y0 + 0.02 * (y1 - y0), 300
for i, c in enumerate(["#333333", "#ffffff", "#333333"]):
    ax.add_patch(plt.Rectangle((xb + i * km * 1e3 / 3, yb), km * 1e3 / 3, 9e3, facecolor=c, edgecolor="#333333",
                               linewidth=0.5))
for i in range(4):
    ax.text(xb + i * km * 1e3 / 3 - (14e3 if i == 3 else 0), yb + 16e3, f"{int(i * km / 3)}" + (" km" if i == 3 else ""),
            ha="center" if i < 3 else "left", va="bottom", fontsize=7.5, color=TINTA)
xn, yn = x0 + 0.05 * (x1 - x0), y0 + 0.17 * (y1 - y0)
ax.annotate("N", xy=(xn, yn + 75e3), xytext=(xn, yn), ha="center", va="center", fontsize=9, color=TINTA,
            arrowprops=dict(arrowstyle="-|>", color="#333333", linewidth=1))
ax.set_axis_off()
ax.set_aspect("equal")
fig.text(0.5, 0.012,
         f"Residuo = NBI observado − NBI ajustado por MCO. I de Moran de los residuos (k = {K_BASE}) = "
         f"{es(b['I de Moran de residuos'], 3)}.\nProyección azimutal equidistante centrada en Bolivia (lat −16,5°, lon −64,5°). "
         "Límites municipales: Lab TecnoSocial (2026), CPV-2024, simplificados a 700 m.",
         ha="center", fontsize=6.5, color=GRIS, linespacing=1.4)
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.045)
fig.savefig(f"{out}/fig14_mapa_residuos_mco.png", dpi=300, facecolor="white")
plt.close(fig)
print("\nFiguras guardadas.")
