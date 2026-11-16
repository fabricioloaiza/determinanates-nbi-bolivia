# -*- coding: utf-8 -*-
"""
06_hipotesis.py  -  Etapa 6: comprobación de hipótesis (capítulo 4.2)

Uso:
    python 06_hipotesis.py <base_analisis_343.csv> <centroides_municipios.csv>
                           <etapa5_tablas.xlsx> <carpeta_salida>

Modelo de contraste (aprobado): SEM estimado con GM_Error_Het (Arraiz et al., 2010), matriz k-NN
con k = 5 (AIC), NBI ~ ln VIIRS + NDVI + MNDWI + TO + ln WorldCover, 343 municipios.

Regla de decisión (apartado 3.3.2 de la tesis): prueba z de cada coeficiente al 5 %.
  - VIIRS, cobertura construida y TO (H1 de signo negativo): se rechaza H0 si p bilateral < 0,05
    y el coeficiente es negativo.
  - NDVI y MNDWI (H1 sin signo): se rechaza H0 si p bilateral < 0,05.
  Como complemento se informa la prueba unilateral (H1: β < 0, p = Φ(z)), que es la forma
  estándar de contrastar una H1 direccional; solo cambia la decisión cuando 1,645 < |z| < 1,96.

Hipótesis general: prueba de Wald conjunta (matriz de varianzas robusta de GM_Error_Het) de que los
cinco coeficientes son cero; también el bloque de las cuatro variables satelitales.

Robustez de cada decisión:
  - k = 2 (criterio del pseudo-R², el del modelo de referencia; el apartado 3.3.1 pide presentar
    ambos k cuando los criterios difieren) y k = 2 a 15;
  - las 12 pruebas de la Etapa 5 (se leen de etapa5_tablas.xlsx, hoja T24_robustez).

Salidas: etapa6_tablas.xlsx (T28–T32) y fig21_contraste_hipotesis.png.
"""
import argparse
import warnings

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

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("centroides"); ap.add_argument("etapa5"); ap.add_argument("salida")
a = ap.parse_args()
out = a.salida.rstrip("/")

K, K_PSEUDO, ALFA = 5, 2, 0.05
Z2, Z1 = stats.norm.ppf(1 - ALFA / 2), stats.norm.ppf(1 - ALFA)   # 1,960 y 1,645
TINTA, GRIS = "#222222", "#6b6b6b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})
coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))

# ------------------------------------------------------------------ datos
df = pd.read_csv(a.base, dtype={"codigo_ine": str})
cent = pd.read_csv(a.centroides, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343 and df[["x_aeqd_m", "y_aeqd_m"]].notna().all().all()
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
XV = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
y = df[["NBI"]].to_numpy()
X = df[XV].to_numpy()
xy = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()

# Hipótesis específicas del apartado 1.4, en el orden de la tesis.
# (código, variable, rol en la Etapa 5, nombre, tipo de H1, texto de H1)
HIP = [
    ("HE1", "ln_viirs", "VIIRS", "Luminosidad nocturna (ln VIIRS)", "neg",
     "La luminosidad nocturna incide negativamente en el NBI"),
    ("HE2", "ndvi", "NDVI", "Vegetación (NDVI)", "dos",
     "El NDVI incide de manera significativa en el NBI, controlada la dependencia espacial"),
    ("HE3", "mndwi", "MNDWI", "Agua (MNDWI)", "dos",
     "El MNDWI incide de manera significativa en el NBI, controlada la dependencia espacial"),
    ("HE4", "ln_wc", "Construido", "Cobertura construida (ln WorldCover)", "neg",
     "La cobertura urbana/edificada incide negativamente en el NBI"),
    ("HE5", "TO", "TO", "Tasa de Ocupación", "neg",
     "La Tasa de Ocupación incide negativamente en el NBI"),
]


def knn(k):
    w = KNN.from_array(xy, k=k)
    w.transform = "r"
    return w


def sem(k):
    return spreg.GM_Error_Het(y, X, knn(k), name_y="NBI", name_x=XV)


def decide(coef, z, tipo):
    """Regla de la tesis (3.3.2) y prueba unilateral complementaria. Devuelve (regla, unilateral)."""
    p2 = 2 * stats.norm.sf(abs(z))
    if tipo == "dos":
        return p2 < ALFA, p2 < ALFA
    return (p2 < ALFA) and (coef < 0), stats.norm.cdf(z) < ALFA


def veredicto(rechaza, coef, z, tipo):
    if rechaza:
        return "Se rechaza H0"
    if tipo == "neg" and coef > 0 and 2 * stats.norm.sf(abs(z)) < ALFA:
        return "No se rechaza H0 (signo contrario, significativo)"
    return "No se rechaza H0"


m5, m2 = sem(K), sem(K_PSEUDO)
modelos_k = {k: (m5 if k == K else m2 if k == K_PSEUDO else sem(k)) for k in range(2, 16)}

# ------------------------------------------------------------------ Etapa 5 (12 pruebas)
t24 = pd.read_excel(a.etapa5, sheet_name="T24_robustez")
assert t24["Especificación"].iloc[0] == "Modelo principal (k = 5)" and len(t24) == 13
chk = t24.iloc[0]
for j, (_, v, rol, *_r) in enumerate(HIP, start=1):   # el principal de la Etapa 5 debe ser este mismo modelo
    assert abs(chk[f"{rol}: coef."] - m5.betas[XV.index(v) + 1, 0]) < 1e-8, f"No coincide {rol} con la Etapa 5"
pruebas5 = t24.iloc[1:].reset_index(drop=True)

# ------------------------------------------------------------------ T28: contraste de hipótesis específicas
filas = []
for cod, v, rol, nombre, tipo, h1 in HIP:
    j = XV.index(v) + 1
    b, ee, z = m5.betas[j, 0], m5.std_err[j], m5.z_stat[j][0]
    p2 = m5.z_stat[j][1]
    regla, unil = decide(b, z, tipo)
    b2, z2 = m2.betas[j, 0], m2.z_stat[j][0]
    regla2, _ = decide(b2, z2, tipo)
    # k = 2 a 15
    reglas_k = {k: decide(m.betas[j, 0], m.z_stat[j][0], tipo)[0] for k, m in modelos_k.items()}
    igual_k = sum(r == regla for r in reglas_k.values())
    # Etapa 5
    r5 = [decide(r[f"{rol}: coef."], r[f"{rol}: z"], tipo)[0] for _, r in pruebas5.iterrows()]
    u5 = [decide(r[f"{rol}: coef."], r[f"{rol}: z"], tipo)[1] for _, r in pruebas5.iterrows()]
    cambian = [e for e, r in zip(pruebas5["Especificación"], r5) if r != regla]
    cambian_u = [e for e, r in zip(pruebas5["Especificación"], u5) if r != unil]
    filas.append({
        "Hipótesis": cod, "Variable": nombre, "H1": h1,
        "Tipo de prueba (regla 3.3.2)": "z bilateral al 5 % + signo negativo" if tipo == "neg" else "z bilateral al 5 %",
        "Signo esperado": "−" if tipo == "neg" else "sin signo",
        "Coeficiente (k = 5)": b, "EE robusto": ee, "z": z,
        "IC 95 % inferior": b - Z2 * ee, "IC 95 % superior": b + Z2 * ee,
        "p bilateral": p2,
        "p unilateral (H1: β < 0)": stats.norm.cdf(z) if tipo == "neg" else np.nan,
        "Decisión (regla de la tesis)": veredicto(regla, b, z, tipo),
        "Decisión con prueba unilateral": (("Se rechaza H0" if unil else "No se rechaza H0")
                                           if tipo == "neg" else "—"),
        "Coeficiente (k = 2)": b2, "z (k = 2)": z2, "Decisión (k = 2)": veredicto(regla2, b2, z2, tipo),
        "k = 2 a 15 con la misma decisión": f"{igual_k} de 14",
        "Etapa 5: pruebas con la misma decisión": f"{len(r5) - len(cambian)} de {len(r5)}",
        "Etapa 5: pruebas donde cambia": "; ".join(cambian) or "—",
        "Etapa 5: cambia con prueba unilateral": ("; ".join(cambian_u) or "—") if tipo == "neg" else "—",
    })
t28 = pd.DataFrame(filas)

# ------------------------------------------------------------------ T29: magnitud de los efectos
de_nbi = df.NBI.std(ddof=1)
CAMBIO = {  # cambio natural en la variable original y su equivalente en el regresor
    "ln_viirs": ("Duplicar la luminosidad nocturna", np.log(2)),
    "ndvi": ("NDVI +0,10", 0.10),
    "mndwi": ("MNDWI +0,10", 0.10),
    "TO": ("TO +1 punto porcentual", 1.0),
    "ln_wc": ("Duplicar la cobertura construida", np.log(2)),
}
mag = []
for cod, v, rol, nombre, tipo, _ in HIP:
    j = XV.index(v) + 1
    b, ee = m5.betas[j, 0], m5.std_err[j]
    etq, d = CAMBIO[v]
    de_x = df[v].std(ddof=1)
    mag.append({"Hipótesis": cod, "Variable": nombre, "Cambio considerado": etq,
                "Efecto en el NBI (puntos)": b * d, "IC 95 % inferior": (b - Z2 * ee) * d,
                "IC 95 % superior": (b + Z2 * ee) * d,
                "DE de la variable en el modelo": de_x, "Efecto de +1 DE (puntos de NBI)": b * de_x,
                "IC 95 % inferior (1 DE)": (b - Z2 * ee) * de_x, "IC 95 % superior (1 DE)": (b + Z2 * ee) * de_x,
                "Beta estandarizado (DE de NBI)": b * de_x / de_nbi})
t29 = pd.DataFrame(mag)

# ------------------------------------------------------------------ T30: hipótesis general y pruebas conjuntas


def wald(m, idx):
    bb = m.betas[idx, 0]
    wv = float(bb @ np.linalg.solve(m.vm[np.ix_(idx, idx)], bb))
    return wv, len(idx), stats.chi2.sf(wv, len(idx))


conj = []
for etiqueta, m in (("k = 5 (principal)", m5), ("k = 2 (pseudo-R²)", m2)):
    for nombre, vars_ in (("Las cinco variables = 0 (hipótesis general)", XV),
                          ("Las cuatro variables satelitales = 0", ["ln_viirs", "ndvi", "mndwi", "ln_wc"]),
                          ("Urbanización: VIIRS y cobertura construida = 0", ["ln_viirs", "ln_wc"])):
        wv, gl, p = wald(m, [XV.index(v) + 1 for v in vars_])
        conj.append({"Modelo": etiqueta, "Prueba": nombre, "Wald χ²": wv, "gl": gl, "p": p})
    zl = m.z_stat[-1][0]
    conj.append({"Modelo": etiqueta, "Prueba": "Dependencia espacial: λ = 0 (z² = Wald)", "Wald χ²": zl ** 2,
                 "gl": 1, "p": m.z_stat[-1][1]})
t30 = pd.DataFrame(conj)

t31 = pd.DataFrame([{"Modelo": e, "λ": m.betas[-1, 0], "EE λ": m.std_err[-1], "z λ": m.z_stat[-1][0],
                     "Pseudo-R²": m.pr2, "n": m.n} for e, m in (("k = 5 (principal)", m5), ("k = 2 (pseudo-R²)", m2))])

# ------------------------------------------------------------------ T32: decisión por k (2 a 15)
t32 = pd.DataFrame([{"k": k, **{f"{cod} coef.": m.betas[XV.index(v) + 1, 0] for cod, v, *_ in HIP},
                     **{f"{cod} z": m.z_stat[XV.index(v) + 1][0] for cod, v, *_ in HIP},
                     **{f"{cod} decisión": veredicto(decide(m.betas[XV.index(v) + 1, 0], m.z_stat[XV.index(v) + 1][0],
                                                            tipo)[0], m.betas[XV.index(v) + 1, 0],
                                                     m.z_stat[XV.index(v) + 1][0], tipo)
                        for cod, v, _, _, tipo, _ in HIP}} for k, m in modelos_k.items()])

with pd.ExcelWriter(f"{out}/etapa6_tablas.xlsx", engine="openpyxl") as xw:
    t28.to_excel(xw, "T28_contraste_hipotesis", index=False)
    t29.to_excel(xw, "T29_magnitud_efectos", index=False)
    t30.to_excel(xw, "T30_hipotesis_general", index=False)
    t31.to_excel(xw, "T31_dependencia_espacial", index=False)
    t32.to_excel(xw, "T32_decision_por_k", index=False)

pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 140,
              "display.float_format", lambda x: f"{x:,.4f}")
print("== T28 ==")
for _, r in t28.iterrows():
    print(r.to_string(), "\n")
print("== T29 ==\n", t29.to_string(index=False))
print("\n== T30 ==\n", t30.to_string(index=False))
print("\n== T31 ==\n", t31.to_string(index=False))
print("\n== T32 (decisiones) ==\n", t32[["k"] + [c for c in t32 if c.endswith("decisión")]].to_string(index=False))

# ------------------------------------------------------------------ figura 21
COLOR = {"Se rechaza H0": "#2f6f9f", "No se rechaza H0": "#8c8c8c",
         "No se rechaza H0 (signo contrario, significativo)": "#c2662d"}
CORTO = {"HE1": "Luminosidad (ln VIIRS)", "HE2": "Vegetación (NDVI)", "HE3": "Agua (MNDWI)",
         "HE4": "Construido (ln WorldCover)", "HE5": "Tasa de Ocupación"}
fig, ax = plt.subplots(figsize=(8.6, 5.0))
ypos = np.arange(len(HIP))[::-1]
for yy, (_, r), (_, mg) in zip(ypos, t28.iterrows(), t29.iterrows()):
    c = COLOR[r["Decisión (regla de la tesis)"]]
    ax.plot([mg["IC 95 % inferior (1 DE)"], mg["IC 95 % superior (1 DE)"]], [yy, yy], color=c, linewidth=2,
            solid_capstyle="round", zorder=2)
    ax.scatter(mg["Efecto de +1 DE (puntos de NBI)"], yy, s=58, color=c, edgecolor="white", linewidth=2, zorder=3)
    de_x = mg["DE de la variable en el modelo"]
    ax.scatter(r["Coeficiente (k = 2)"] * de_x, yy + 0.24, s=30, facecolor="white", edgecolor=c, linewidth=1.3,
               zorder=3)
ax.axvline(0, color="#444444", linewidth=0.8, zorder=1)
ax.set_yticks(ypos)
ax.set_yticklabels([f"{r['Hipótesis']}  {CORTO[r['Hipótesis']]}\nH1: {'β < 0' if r['Signo esperado'] == '−' else 'β ≠ 0'}"
                    for _, r in t28.iterrows()], fontsize=8.5, color=TINTA)
ax.set_xlabel("Efecto sobre el NBI de un aumento de 1 desviación estándar\n(puntos porcentuales)")
ax.xaxis.set_major_formatter(coma)
ax.grid(axis="x", color="#e6e6e6", linewidth=0.6, zorder=0)
ax.set_ylim(-0.6, len(HIP) - 0.3)
mezcla = matplotlib.transforms.blended_transform_factory(ax.transAxes, ax.transData)
ax.text(1.04, len(HIP) - 0.45, "Decisión (k = 5)", transform=mezcla, fontsize=8, color=GRIS, va="center",
        ha="left", fontweight="bold", clip_on=False)
for yy, (_, r) in zip(ypos, t28.iterrows()):
    txt = r["Decisión (regla de la tesis)"].replace(" (signo contrario, significativo)", "\nsigno contrario al esperado")
    ax.text(1.04, yy, f"{txt}\nz = {r['z']:.2f}".replace(".", ",").replace("-", "−"), transform=mezcla,
            va="center", ha="left", fontsize=7.8, color=TINTA, linespacing=1.25, clip_on=False)
leg = [Line2D([], [], marker="o", color=COLOR["Se rechaza H0"], markersize=7, markeredgecolor="white",
              linewidth=2, label="Se rechaza H0"),
       Line2D([], [], marker="o", color=COLOR["No se rechaza H0"], markersize=7, markeredgecolor="white",
              linewidth=2, label="No se rechaza H0"),
       Line2D([], [], marker="o", color=COLOR["No se rechaza H0 (signo contrario, significativo)"], markersize=7,
              markeredgecolor="white", linewidth=2, label="No se rechaza H0: signo contrario"),
       Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=GRIS, markersize=5.5,
              label="Estimación con k = 2 (pseudo-R²)")]
ax.legend(handles=leg, loc="lower left", bbox_to_anchor=(-0.02, 1.01), ncol=2, frameon=False, fontsize=7.8,
          handletextpad=0.4, columnspacing=1.6)
fig.text(0.01, 0.012, "SEM por GMM robusto a heterocedasticidad (Arraiz et al., 2010); matriz k-NN, k = 5, "
         "estandarizada por filas; n = 343.\nPunto lleno y barra: efecto e IC 95 % con k = 5. "
         "Regla de decisión (apartado 3.3.2): z al 5 %; para H1 de signo negativo se exige además β < 0.\n"
         "DE = desviación estándar de la variable tal como entra al modelo.",
         fontsize=6.6, color=GRIS, linespacing=1.4)
fig.subplots_adjust(left=0.25, right=0.74, top=0.86, bottom=0.21)
fig.savefig(f"{out}/fig21_contraste_hipotesis.png", dpi=300, facecolor="white")
plt.close(fig)
print("\nFigura guardada.")
