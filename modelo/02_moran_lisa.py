# -*- coding: utf-8 -*-
"""
02_moran_lisa.py  -  Etapa 2: autocorrelación espacial del NBI

Uso:
    python 02_moran_lisa.py <base_analisis_343.csv> <centroides_municipios.csv>
                            <vecinos_reina.csv> <municipios_simplificado.geojson> <carpeta_salida>

Qué hace:
    1. I de Moran global del NBI con matrices k-NN (k = 2 a 15) construidas sobre los
       centroides en metros (x_aeqd_m, y_aeqd_m), estandarizadas por filas, 9999 permutaciones.
    2. LISA (Moran local) con k = entero más cercano al número medio de vecinos por
       contigüidad tipo reina (criterio aprobado: k intermedio para la Etapa 2; el k del
       modelo se elige recién en la Etapa 4). Corrección de comparaciones múltiples con
       FDR de Benjamini-Hochberg (alfa = 0,05).
    3. Sensibilidad del LISA a k = 2 a 15.

La matriz tipo reina solo se usa aquí para fijar el k del LISA; la estimación con reina
queda para la Etapa 5 (robustez).

Salidas: etapa2_tablas.xlsx, fig5_moran_segun_k.png, fig6_diagrama_moran_k<K>.png,
         fig7_mapa_lisa_fdr_k<K>.png, fig8_mapa_lisa_sin_correccion_k<K>.png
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
from libpysal.weights import KNN
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from scipy.spatial import cKDTree
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("ignore")
base_csv, cent_csv, vec_csv, geojson, out = sys.argv[1:6]
out = out.rstrip("/")

SEMILLA = 20261113          # semilla fija: resultados reproducibles
PERMUTACIONES = 9999        # p mínimo = 1/10000 < 0,05/343, necesario para que la FDR pueda rechazar
ALFA = 0.05
K_RANGO = range(2, 16)
CRS_AEQD = "+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs"
TINTA, GRIS = "#222222", "#6b6b6b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})


def es(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))

# ------------------------------------------------------------------ datos
df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(cent_csv, dtype={"codigo_ine": str})
vec = pd.read_csv(vec_csv, dtype=str)
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343 and df[["x_aeqd_m", "y_aeqd_m"]].notna().all().all()
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
y = df.NBI.to_numpy()
n = len(y)

# k del LISA: entero más cercano al número medio de vecinos tipo reina (incluye a Coipasa con 0)
grado = vec.groupby("codigo_ine").size().reindex(df.codigo_ine, fill_value=0)
K_LISA = int(np.floor(grado.mean() + 0.5))
print(f"Vecinos tipo reina: media {grado.mean():.3f}, mediana {grado.median():.0f}, "
      f"rango {grado.min()}–{grado.max()}, islas {int((grado == 0).sum())} -> k del LISA = {K_LISA}")

arbol = cKDTree(coords)
dist_vecinos, _ = arbol.query(coords, k=max(K_RANGO) + 1)   # columna 0 = el propio punto


def matriz_knn(k):
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    return w


# ------------------------------------------------------------------ 1. Moran global por k
filas = []
for k in K_RANGO:
    w = matriz_knn(k)
    np.random.seed(SEMILLA)
    mi = esda.Moran(y, w, permutations=PERMUTACIONES)
    dk = dist_vecinos[:, k] / 1000
    filas.append({"k": k, "I de Moran": mi.I, "E[I]": mi.EI, "Media simulada": mi.EI_sim,
                  "Desv. simulada": mi.seI_sim, "z (permutaciones)": mi.z_sim,
                  "p (permutaciones)": mi.p_sim, "z (normalidad)": mi.z_norm, "p (normalidad, 2 colas)": mi.p_norm,
                  "Distancia al k-ésimo vecino, mediana (km)": np.median(dk),
                  "Distancia al k-ésimo vecino, máx. (km)": dk.max(),
                  "% de vínculos recíprocos": 100 * np.mean([i in w.neighbors[j] for i in w.neighbors
                                                              for j in w.neighbors[i]])})
t6 = pd.DataFrame(filas)

# ------------------------------------------------------------------ 2. LISA


def lisa(k):
    w = matriz_knn(k)
    lm = esda.Moran_Local(y, w, permutations=PERMUTACIONES, seed=SEMILLA, n_jobs=1, alternative="directed")
    rechazo, q_bh, _, _ = multipletests(lm.p_sim, alpha=ALFA, method="fdr_bh")
    return w, lm, rechazo, q_bh


CUAD = {1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"}   # q de esda (geoda_quads=False)
ORDEN_CAT = ["Alto-Alto", "Bajo-Bajo", "Alto-Bajo", "Bajo-Alto", "No significativo"]


def categorias(lm, signif):
    return np.where(signif, pd.Series(lm.q).map(CUAD).to_numpy(), "No significativo")


w, lm, rech, q_bh = lisa(K_LISA)
cat_fdr = categorias(lm, rech)
cat_sc = categorias(lm, lm.p_sim < ALFA)

# Verificación independiente del I global con la misma matriz (fórmula directa)
z = y - y.mean()
Wd = np.zeros((n, n))
for i, (vecinos, pesos) in enumerate(zip(w.neighbors.values(), w.weights.values())):
    Wd[i, vecinos] = pesos
I_directo = (z @ Wd @ z) / (z @ z)
I_esda = float(t6.loc[t6.k == K_LISA, "I de Moran"].iloc[0])
assert abs(I_directo - I_esda) < 1e-12, (I_directo, I_esda)
assert abs(lm.Is.sum() / (n - 1) - I_directo) < 1e-10      # en esda, la suma de los Ii es (n-1)·I
lm2 = esda.Moran_Local(y, w, permutations=PERMUTACIONES, seed=SEMILLA, n_jobs=1, alternative="directed")
assert np.array_equal(lm.p_sim, lm2.p_sim)                  # reproducible con la semilla
umbral_esda = esda.fdr(lm.p_sim, ALFA)
assert int((lm.p_sim <= umbral_esda).sum()) == int(rech.sum())   # misma decisión que esda.fdr
print(f"Verificación: I directo {I_directo:.6f} = esda {I_esda:.6f}; suma Ii/(n-1) coincide; "
      f"p reproducibles; FDR coincide con esda.fdr (umbral p ≤ {umbral_esda:.5f})")

t7 = pd.DataFrame({"Categoría": ORDEN_CAT,
                   "Sin corrección (p < 0,05)": [int((cat_sc == c).sum()) for c in ORDEN_CAT],
                   "Con FDR (q < 0,05)": [int((cat_fdr == c).sum()) for c in ORDEN_CAT]})
t8 = pd.DataFrame({"codigo_ine": df.codigo_ine, "Departamento": df.Departamento, "Municipio/TIOC": df["Municipio/TIOC"],
                   "NBI": y, "Rezago espacial del NBI": w.sparse @ y, "Ii": lm.Is, "z simulado": lm.z_sim,
                   "p (permutaciones)": lm.p_sim, "q (FDR B-H)": q_bh, "Cuadrante": pd.Series(lm.q).map(CUAD),
                   "Categoría con FDR": cat_fdr, "Categoría sin corrección": cat_sc})

# ------------------------------------------------------------------ 3. sensibilidad a k
cats = {}
filas = []
for k in K_RANGO:
    _, lmk, rk, _ = lisa(k) if k != K_LISA else (w, lm, rech, q_bh)
    ck = categorias(lmk, rk)
    cats[k] = ck
    fila = {"k": k}
    fila.update({c: int((ck == c).sum()) for c in ORDEN_CAT})
    fila[f"% igual que k = {K_LISA}"] = 100 * np.mean(ck == cat_fdr)
    sig = cat_fdr != "No significativo"
    fila[f"% de los significativos con k = {K_LISA} que se mantienen"] = 100 * np.mean(ck[sig] == cat_fdr[sig])
    filas.append(fila)
t9 = pd.DataFrame(filas)
cats = pd.DataFrame(cats)
t8["Veces con la misma categoría (k = 2 a 15)"] = (cats.values == cat_fdr[:, None]).sum(axis=1)
t10 = pd.crosstab(t8.Departamento, t8["Categoría con FDR"]).reindex(columns=ORDEN_CAT, fill_value=0)
t10["Total"] = t10.sum(axis=1)

with pd.ExcelWriter(f"{out}/etapa2_tablas.xlsx", engine="openpyxl") as xw:
    t6.to_excel(xw, "T6_Moran_global_por_k", index=False)
    t7.to_excel(xw, f"T7_LISA_resumen_k{K_LISA}", index=False)
    t8.to_excel(xw, f"T8_LISA_municipios_k{K_LISA}", index=False)
    t9.to_excel(xw, "T9_LISA_sensibilidad_k", index=False)
    t10.to_excel(xw, "T10_LISA_por_departamento")

pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", lambda x: f"{x:,.4f}")
print("\n== T6 Moran global ==\n", t6.to_string(index=False))
print("\n== T7 LISA ==\n", t7.to_string(index=False))
print("\n== T9 sensibilidad ==\n", t9.to_string(index=False))
print("\n== T10 por departamento ==\n", t10.to_string())
sig = t8[t8["Categoría con FDR"] != "No significativo"].sort_values(["Categoría con FDR", "NBI"])
print("\n== Significativos con FDR ==\n", sig[["codigo_ine", "Departamento", "Municipio/TIOC", "NBI",
                                            "Rezago espacial del NBI", "p (permutaciones)", "q (FDR B-H)",
                                            "Categoría con FDR",
                                            "Veces con la misma categoría (k = 2 a 15)"]].to_string(index=False))

# ------------------------------------------------------------------ figuras
AZUL = "#3b6ea5"
# Figura 5: I de Moran según k
fig, ax = plt.subplots(figsize=(5.6, 3.6))
ax.plot(t6.k, t6["I de Moran"], color=AZUL, linewidth=2, marker="o", markersize=5)
ax.axhline(t6["E[I]"].iloc[0], color=GRIS, linewidth=1, linestyle="--")
ax.text(2, t6["E[I]"].iloc[0] + 0.012, "Valor esperado sin autocorrelación: E[I] = −1/(n−1)", va="bottom",
        fontsize=7.5, color=GRIS)
fila = t6[t6.k == K_LISA].iloc[0]
ax.annotate(f"k = {K_LISA} (LISA): I = {es(fila['I de Moran'], 3)}", (K_LISA, fila["I de Moran"]),
            xytext=(K_LISA + 1.2, fila["I de Moran"] + 0.08), fontsize=8, color=TINTA,
            arrowprops=dict(arrowstyle="-", color=GRIS, linewidth=0.8))
ax.set_xlabel("Número de vecinos más cercanos (k)")
ax.set_ylabel("I de Moran global del NBI")
ax.set_xticks(list(K_RANGO))
ax.set_ylim(min(0, t6["E[I]"].min()) - 0.02, max(t6["I de Moran"]) + 0.17)
ax.yaxis.set_major_formatter(coma)
ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
ax.text(0.99, 0.97, f"p (9999 permutaciones) = {es(t6['p (permutaciones)'].max(), 4)} en todos los k",
        transform=ax.transAxes, ha="right", va="top", fontsize=7.5, color=GRIS)
fig.tight_layout()
fig.savefig(f"{out}/fig5_moran_segun_k.png", dpi=300, facecolor="white")
plt.close(fig)

# Colores LISA (convención GeoDa) y gris para no significativos
COL = {"Alto-Alto": "#d7191c", "Bajo-Bajo": "#2c7bb6", "Alto-Bajo": "#fdae61", "Bajo-Alto": "#abd9e9",
       "No significativo": "#e6e6e6"}

# Figura 6: diagrama de dispersión de Moran
zs = (y - y.mean()) / y.std()
lag = w.sparse @ zs
fig, ax = plt.subplots(figsize=(5.4, 5.0))
for c in ["No significativo", "Bajo-Alto", "Alto-Bajo", "Bajo-Bajo", "Alto-Alto"]:
    m = cat_fdr == c
    ax.scatter(zs[m], lag[m], s=14 if c == "No significativo" else 20, color=COL[c],
               edgecolor="#999999" if c == "No significativo" else "white", linewidth=0.4,
               label=f"{c} (n = {m.sum()})", zorder=2 if c == "No significativo" else 3)
b = np.polyfit(zs, lag, 1)
xs = np.array([zs.min(), zs.max()])
ax.plot(xs, np.polyval(b, xs), color=TINTA, linewidth=1.2, zorder=4)
ax.axhline(0, color=GRIS, linewidth=0.7)
ax.axvline(0, color=GRIS, linewidth=0.7)
ax.set_xlabel("NBI estandarizado")
ax.set_ylabel(f"Rezago espacial del NBI estandarizado (k = {K_LISA})")
ax.text(0.02, 0.98, f"I de Moran = {es(I_directo, 3)} (pendiente)", transform=ax.transAxes, va="top",
        fontsize=8.5, color=TINTA)
for xq, yq, t in [(0.97, 0.97, "Alto-Alto"), (0.03, 0.03, "Bajo-Bajo"), (0.97, 0.03, "Alto-Bajo"),
                  (0.03, 0.90, "Bajo-Alto")]:
    ax.text(xq, yq, t, transform=ax.transAxes, ha="right" if xq > 0.5 else "left",
            va="top" if yq > 0.5 else "bottom", fontsize=7.5, color=GRIS)
ax.legend(title="Categoría LISA con FDR", fontsize=7.5, title_fontsize=8, frameon=False, loc="lower right",
          bbox_to_anchor=(1.0, 0.07))
ax.xaxis.set_major_formatter(coma)
ax.yaxis.set_major_formatter(coma)
fig.tight_layout()
fig.savefig(f"{out}/fig6_diagrama_moran_k{K_LISA}.png", dpi=300, facecolor="white")
plt.close(fig)

# Mapas LISA
g = gpd.read_file(geojson)[["codigo_ine", "geometry"]].to_crs(CRS_AEQD)
g = g.merge(t8[["codigo_ine", "Categoría con FDR", "Categoría sin corrección"]], on="codigo_ine",
            how="left", validate="one_to_one")
assert len(g) == 343 and g["Categoría con FDR"].notna().all()
g["dep"] = g.codigo_ine.str[:2]
dep = g.dissolve("dep").geometry.buffer(1500).buffer(-1500)
NOMBRES_DEP = {"01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
               "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando"}
NOTA = ("Proyección azimutal equidistante centrada en Bolivia (lat −16,5°, lon −64,5°). "
        "Límites municipales: Lab TecnoSocial (2026), CPV-2024, simplificados a 700 m.")


def escala_y_norte(ax, km=300, fs=7.5):
    x0, y0, x1, y1 = g.total_bounds
    xb, yb = x0 + 0.03 * (x1 - x0), y0 + 0.02 * (y1 - y0)
    for i, c in enumerate(["#333333", "#ffffff", "#333333"]):
        ax.add_patch(plt.Rectangle((xb + i * km * 1e3 / 3, yb), km * 1e3 / 3, 9e3, facecolor=c,
                                   edgecolor="#333333", linewidth=0.5))
    for i in range(4):
        ax.text(xb + i * km * 1e3 / 3 - (14e3 if i == 3 else 0), yb + 16e3,
                f"{int(i * km / 3)}" + (" km" if i == 3 else ""), ha="center" if i < 3 else "left",
                va="bottom", fontsize=fs, color=TINTA)
    xn, yn = x0 + 0.05 * (x1 - x0), y0 + 0.17 * (y1 - y0)
    ax.annotate("N", xy=(xn, yn + 75e3), xytext=(xn, yn), ha="center", va="center", fontsize=fs + 1.5,
                color=TINTA, arrowprops=dict(arrowstyle="-|>", color="#333333", linewidth=1))


def mapa_lisa(columna, titulo, archivo, pie):
    fig, ax = plt.subplots(figsize=(7.4, 8.3))
    g.plot(ax=ax, color=g[columna].map(COL), edgecolor="white", linewidth=0.2)
    dep.boundary.plot(ax=ax, color="#333333", linewidth=0.7)
    for cod, geom in dep.items():
        p = geom.representative_point()
        ax.annotate(NOMBRES_DEP[cod], (p.x, p.y), ha="center", va="center", fontsize=8.5, color=TINTA,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
    handles = [Patch(facecolor=COL[c], edgecolor="#999999", linewidth=0.4,
                     label=f"{c}  (n = {int((g[columna] == c).sum())})") for c in ORDEN_CAT]
    ax.legend(handles=handles, title=titulo, loc="upper right", bbox_to_anchor=(1.0, 1.0), frameon=False,
              fontsize=8.5, title_fontsize=9, alignment="left")
    escala_y_norte(ax)
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.text(0.5, 0.012, pie + "\n" + NOTA, ha="center", fontsize=6.5, color=GRIS, linespacing=1.4)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.06)
    fig.savefig(f"{out}/{archivo}", dpi=300, facecolor="white")
    plt.close(fig)


base_pie = (f"Moran local del NBI 2024; matriz de {K_LISA} vecinos más cercanos (centroides), estandarizada por filas; "
            f"{PERMUTACIONES} permutaciones condicionales.\n")
mapa_lisa("Categoría con FDR", f"Clústeres LISA del NBI\n(k = {K_LISA}; FDR, q < 0,05)",
          f"fig7_mapa_lisa_fdr_k{K_LISA}.png", base_pie + "Significancia corregida por comparaciones múltiples con FDR (Benjamini-Hochberg).")
mapa_lisa("Categoría sin corrección", f"Clústeres LISA del NBI\n(k = {K_LISA}; sin corrección, p < 0,05)",
          f"fig8_mapa_lisa_sin_correccion_k{K_LISA}.png",
          base_pie + "Sin corrección por comparaciones múltiples: solo para comparar con el mapa corregido por FDR.")
print("\nFiguras guardadas.")
