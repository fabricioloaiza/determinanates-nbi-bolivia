# -*- coding: utf-8 -*-
"""
05_robustez.py  -  Etapa 5: pruebas de robustez del modelo SEM

Uso:
    python 05_robustez.py <base_analisis_343.csv> <centroides_municipios.csv> <vecinos_reina.csv>
                          <carpeta_salida> [--altitud altitud_srtm.csv]

Modelo principal (aprobado): SEM estimado con GM_Error_Het, matriz k-NN con k = 5 (AIC),
NBI ~ ln VIIRS + NDVI + MNDWI + TO + ln WorldCover.

Cada prueba cambia UNA cosa respecto del modelo principal:
    R1  Dynamic World 2023 en lugar de WorldCover 2021 (ln dw_pct)
    R2  VIIRS enmascarado VNL V2.2 en asinh, con sensibilidad a la escala (×1, ×10, ×100, ×1000)
    R3  Matriz de contigüidad tipo reina: (a) Coipasa unida a su vecino más cercano;
        (b) Coipasa como isla sin vecinos
    R4  Sin Uru Chipaya (n = 342)
    R5  ln VIIRS y su cuadrado (centrado)
    R6  Comparación con Peñafiel: VIIRS como máximo anual por píxel (ln viirs_avg_rad_max)
    R7  Control por región ecológica: altitud media municipal (SRTM), si se entrega --altitud

Salidas: etapa5_tablas.xlsx, fig20_robustez_z.png y fig20a–e (una por variable).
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
from libpysal.weights import KNN, W
from matplotlib.ticker import FuncFormatter
from scipy import stats
from scipy.spatial import cKDTree

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("base"); ap.add_argument("centroides"); ap.add_argument("vecinos"); ap.add_argument("salida")
ap.add_argument("--altitud", default=None)
a = ap.parse_args()
out = a.salida.rstrip("/")

K, SEMILLA, PERMUTACIONES = 5, 20261113, 9999
TINTA, GRIS, AZUL = "#222222", "#6b6b6b", "#3b6ea5"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})
coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))

# ------------------------------------------------------------------ datos
df = pd.read_csv(a.base, dtype={"codigo_ine": str})
cent = pd.read_csv(a.centroides, dtype={"codigo_ine": str})
vec = pd.read_csv(a.vecinos, dtype=str)
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
df["ln_dw"] = np.log(df.dw_pct)
df["ln_viirs_max"] = np.log(df.viirs_avg_rad_max)
df["ln_viirs_c2"] = (df.ln_viirs - df.ln_viirs.mean()) ** 2
for f in (1, 10, 100, 1000):
    df[f"asinh_viirs_d_x{f}"] = np.arcsinh(f * df.viirs_anual_masked)
if a.altitud:
    alt = pd.read_csv(a.altitud, dtype={"codigo_ine": str})
    df = df.merge(alt[["codigo_ine", "elev_media_m", "pct_sobre_3000"]], on="codigo_ine", how="left",
                  validate="one_to_one")
    assert df.elev_media_m.notna().all(), "Faltan municipios en el archivo de altitud"
    df["elev_media_km"] = df.elev_media_m / 1000

BASE_X = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
ROL = {"ln_viirs": "VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "TO", "ln_wc": "Construido"}


def knn(sub):
    w = KNN.from_array(sub[["x_aeqd_m", "y_aeqd_m"]].to_numpy(), k=K)
    w.transform = "r"
    return w


def reina(sub, unir_isla):
    codigos = sub.codigo_ine.tolist()
    vecinos = {c: [] for c in codigos}
    for o, d in zip(vec.codigo_ine, vec.vecino):
        if o in vecinos and d in vecinos:
            vecinos[o].append(d)
    islas = [c for c, v in vecinos.items() if not v]
    if unir_isla:
        xy = sub.set_index("codigo_ine")[["x_aeqd_m", "y_aeqd_m"]]
        arbol = cKDTree(xy.to_numpy())
        for c in islas:
            _, j = arbol.query(xy.loc[c].to_numpy(), k=2)
            mas_cercano = xy.index[j[1]]
            vecinos[c].append(mas_cercano)
            vecinos[mas_cercano].append(c)
    w = W(vecinos, id_order=codigos, silence_warnings=True)
    w.transform = "r"
    return w, islas


def estimar(etiqueta, grupo, xvars, sub=None, w=None, nota=""):
    sub = df if sub is None else sub
    w = knn(sub) if w is None else w
    y = sub[["NBI"]].to_numpy()
    X = sub[xvars].to_numpy()
    m = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=xvars)
    np.random.seed(SEMILLA)
    mi = esda.Moran(np.asarray(m.e_filtered).ravel(), w, permutations=PERMUTACIONES)
    fila = {"Grupo": grupo, "Especificación": etiqueta, "n": len(sub), "Pseudo-R²": m.pr2,
            "λ": m.betas[-1, 0], "z λ": m.z_stat[-1][0],
            "I de Moran residuos filtrados": mi.I, "p (perm.)": mi.p_sim, "Nota": nota}
    # Prueba conjunta: VIIRS y cobertura construida miden urbanización (Spearman 0,77 en la Etapa 0)
    iv = [j for j, v in enumerate(xvars, start=1) if v in ("ln_viirs", "ln_viirs_max") or v.startswith("asinh_viirs_d")]
    ic = [j for j, v in enumerate(xvars, start=1) if v in ("ln_wc", "ln_dw")]
    idx = iv + ic
    bb = m.betas[idx, 0]
    wj = float(bb @ np.linalg.solve(m.vm[np.ix_(idx, idx)], bb))
    fila["Wald conjunto VIIRS + construido"] = wj
    fila["p Wald conjunto"] = stats.chi2.sf(wj, len(idx))
    fila["r (VIIRS, construido)"] = float(np.corrcoef(sub[xvars[iv[0] - 1]], sub[xvars[ic[0] - 1]])[0, 1])
    for j, v in enumerate(xvars, start=1):
        rol = ROL.get(v) or {"ln_dw": "Construido", "ln_viirs_max": "VIIRS"}.get(v) or \
            ("VIIRS" if v.startswith("asinh_viirs_d") else None)
        pref = rol if rol else v
        fila[f"{pref}: variable"] = v
        fila[f"{pref}: coef."] = m.betas[j, 0]
        fila[f"{pref}: EE"] = m.std_err[j]
        fila[f"{pref}: z"] = m.z_stat[j][0]
        fila[f"{pref}: p"] = m.z_stat[j][1]
    return fila, m


filas, modelos = [], {}


def agregar(*args, **kw):
    fila, m = estimar(*args, **kw)
    filas.append(fila)
    modelos[fila["Especificación"]] = (m, kw.get("sub"), args[2])
    return m


agregar("Modelo principal (k = 5)", "Principal", BASE_X)
agregar("R1 Dynamic World 2023", "Cobertura construida", ["ln_viirs", "ndvi", "mndwi", "TO", "ln_dw"])
for f in (1, 10, 100, 1000):
    agregar(f"R2 VIIRS enmascarado, asinh ×{f}", "VIIRS", [f"asinh_viirs_d_x{f}", "ndvi", "mndwi", "TO", "ln_wc"],
            nota="Escala aprobada: ×1" if f == 1 else "Sensibilidad a la escala de asinh")
w_r1, islas = reina(df, unir_isla=True)
agregar("R3a Matriz reina (Coipasa unida a su vecino más cercano)", "Matriz", BASE_X, w=w_r1,
        nota=f"Isla tratada: {', '.join(islas)}")
w_r2, _ = reina(df, unir_isla=False)
agregar("R3b Matriz reina (Coipasa como isla)", "Matriz", BASE_X, w=w_r2, nota="Fila de ceros para Coipasa")
sin_uru = df[df.codigo_ine != "040903"].reset_index(drop=True)
agregar("R4 Sin Uru Chipaya", "Muestra", BASE_X, sub=sin_uru)
m_r5 = agregar("R5 ln VIIRS + (ln VIIRS)² centrado", "Forma funcional", BASE_X + ["ln_viirs_c2"])
agregar("R6 VIIRS máximo anual (comparación con Peñafiel)", "VIIRS", ["ln_viirs_max", "ndvi", "mndwi", "TO", "ln_wc"],
        nota="Variable de Peñafiel; contaminada por incendios (Etapa 0)")
if a.altitud:
    agregar("R7a Control de altitud media (km)", "Región (NDVI)", BASE_X + ["elev_media_km"])
    agregar("R7b Control de % del área sobre 3000 m", "Región (NDVI)", BASE_X + ["pct_sobre_3000"])
t24 = pd.DataFrame(filas)

# Prueba conjunta de los dos términos de VIIRS en R5 (Wald con la matriz robusta de GM_Error_Het)
b = m_r5.betas[[1, 6], 0]
V = m_r5.vm[np.ix_([1, 6], [1, 6])]
wald = float(b @ np.linalg.solve(V, b))
t25 = pd.DataFrame([{"Prueba": "R5: ln VIIRS y su cuadrado conjuntamente = 0", "Wald χ²(2)": wald,
                     "p": stats.chi2.sf(wald, 2)}])

# Coeficientes de los términos adicionales (cuadrado de VIIRS y altitud)
extras = []
for et, (m, sub, xv) in modelos.items():
    for v in ("ln_viirs_c2", "elev_media_km", "pct_sobre_3000"):
        if v in xv:
            j = xv.index(v) + 1
            extras.append({"Especificación": et, "Término": v, "Coeficiente": m.betas[j, 0], "EE": m.std_err[j],
                           "z": m.z_stat[j][0], "p": m.z_stat[j][1]})
t26 = pd.DataFrame(extras)

# Resumen: ¿se mantiene el signo y la significancia al 5 % de cada variable?
ROLES = ["VIIRS", "NDVI", "MNDWI", "TO", "Construido"]
base_f = t24.iloc[0]
res = []
for r in ROLES:
    signo0, sig0 = np.sign(base_f[f"{r}: coef."]), base_f[f"{r}: p"] < 0.05
    pruebas = t24.iloc[1:]
    mismo_signo = int((np.sign(pruebas[f"{r}: coef."]) == signo0).sum())
    misma_sig = int(((pruebas[f"{r}: p"] < 0.05) == sig0).sum())
    cambian = pruebas.loc[(pruebas[f"{r}: p"] < 0.05) != sig0, "Especificación"].tolist()
    res.append({"Variable": r, "Signo en el principal": "+" if signo0 > 0 else "−",
                "Significativa al 5 % en el principal": "Sí" if sig0 else "No",
                "Pruebas con el mismo signo": f"{mismo_signo} de {len(pruebas)}",
                "Pruebas con la misma conclusión al 5 %": f"{misma_sig} de {len(pruebas)}",
                "Pruebas donde cambia la conclusión": "; ".join(cambian) or "—",
                "z mínimo": pruebas[f"{r}: z"].min(), "z máximo": pruebas[f"{r}: z"].max()})
t27 = pd.DataFrame(res)

with pd.ExcelWriter(f"{out}/etapa5_tablas.xlsx", engine="openpyxl") as xw:
    t24.to_excel(xw, "T24_robustez", index=False)
    t27.to_excel(xw, "T25_resumen_conclusiones", index=False)
    t26.to_excel(xw, "T26_terminos_adicionales", index=False)
    t25.to_excel(xw, "T27_wald_VIIRS_cuadrado", index=False)

pd.set_option("display.width", 280, "display.max_columns", 60, "display.float_format", lambda x: f"{x:,.4f}")
cols = ["Especificación", "n", "Pseudo-R²", "λ", "I de Moran residuos filtrados", "p (perm.)",
        "r (VIIRS, construido)", "Wald conjunto VIIRS + construido", "p Wald conjunto"] + \
       [f"{r}: {c}" for r in ROLES for c in ("coef.", "z")]
print("== T24 ==\n", t24[cols].to_string(index=False))
print("\n== Resumen ==\n", t27.to_string(index=False))
print("\n== Términos adicionales ==\n", t26.to_string(index=False))
print("\n== Wald ==\n", t25.to_string(index=False))

# ------------------------------------------------------------------ figuras: estadístico z por prueba
NOM = {"VIIRS": "VIIRS (según la variante)", "NDVI": "NDVI", "MNDWI": "MNDWI", "TO": "Tasa de ocupación",
       "Construido": "Cobertura construida (ln)"}
CORTA = {"Modelo principal (k = 5)": "Modelo principal (k = 5)", "R1 Dynamic World 2023": "R1 Dynamic World 2023",
         "R3a Matriz reina (Coipasa unida a su vecino más cercano)": "R3a Reina (Coipasa unida)",
         "R3b Matriz reina (Coipasa como isla)": "R3b Reina (Coipasa isla)", "R4 Sin Uru Chipaya": "R4 Sin Uru Chipaya",
         "R5 ln VIIRS + (ln VIIRS)² centrado": "R5 VIIRS + VIIRS²",
         "R6 VIIRS máximo anual (comparación con Peñafiel)": "R6 VIIRS máximo (Peñafiel)",
         "R7a Control de altitud media (km)": "R7a Altitud media", "R7b Control de % del área sobre 3000 m": "R7b % área ≥ 3000 m"}
etq = [CORTA.get(e, e.replace("R2 VIIRS enmascarado, asinh", "R2 VIIRS enmasc. asinh")) for e in t24["Especificación"]]
ypos = np.arange(len(t24))[::-1]


def panel(ax, r, con_etiquetas=True):
    z = t24[f"{r}: z"].to_numpy()
    sig = t24[f"{r}: p"].to_numpy() < 0.05
    ax.axvspan(-1.96, 1.96, color="#eeeeee", zorder=0)
    ax.axvline(0, color=TINTA, linewidth=0.8)
    ax.axvline(z[0], color=AZUL, linewidth=0.8, linestyle=":")
    ax.scatter(z[sig], ypos[sig], s=34, color=AZUL, zorder=3, label="p < 0,05")
    ax.scatter(z[~sig], ypos[~sig], s=34, facecolor="white", edgecolor=AZUL, linewidth=1.2, zorder=3,
               label="p ≥ 0,05")
    ax.set_yticks(ypos)
    ax.set_yticklabels(etq if con_etiquetas else [], fontsize=7.5)
    ax.tick_params(axis="y", colors=TINTA, length=0)
    ax.set_title(NOM[r], fontsize=9, loc="left", color=TINTA)
    ax.xaxis.set_major_formatter(coma)
    ax.grid(axis="x", color="#ececec", linewidth=0.6)
    ax.set_axisbelow(True)


for letra, r in zip("abcde", ROLES):
    fig, ax = plt.subplots(figsize=(6.6, 0.32 * len(t24) + 1.4))
    panel(ax, r)
    ax.set_xlabel("Estadístico z (GM_Error_Het)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.text(0.02, 0.012, "Banda gris: |z| < 1,96 (no significativo al 5 %). Línea punteada: modelo principal (k = 5).",
             fontsize=6.8, color=GRIS)
    fig.savefig(f"{out}/fig20{letra}_robustez_z_{r.lower()}.png", dpi=300, facecolor="white")
    plt.close(fig)

fig, axs = plt.subplots(1, 5, figsize=(15, 0.32 * len(t24) + 1.6), gridspec_kw={"width_ratios": [1.35, 1, 1, 1, 1]})
for i, (ax, r) in enumerate(zip(axs, ROLES)):
    panel(ax, r, con_etiquetas=(i == 0))
    ax.set_ylim(-0.6, len(t24) - 0.4)
    ax.set_xlabel("z")
axs[-1].legend(frameon=False, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 1.04), ncol=2)
fig.text(0.01, 0.01, "Estadístico z de cada coeficiente en el SEM (GM_Error_Het). Banda gris: |z| < 1,96. "
         "Línea punteada: modelo principal (k = 5).", fontsize=7, color=GRIS)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out}/fig20_robustez_z.png", dpi=300, facecolor="white")
plt.close(fig)
print("\nFiguras guardadas.")
