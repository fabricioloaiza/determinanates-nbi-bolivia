# -*- coding: utf-8 -*-
"""
12_lisa_k5.py  -  Cálculo complementario: LISA con la matriz del modelo final (k = 5)

Uso:
    python 12_lisa_k5.py <base_analisis_343.csv> <centroides_municipios.csv> <municipios_simplificado.geojson>
                         <carpeta_salida> [--etapa2 etapa2_tablas.xlsx]

El análisis local del Capítulo IV usa k = 6 (entero más cercano al número medio de vecinos tipo reina),
fijado antes de elegir el número de vecinos del modelo (k = 5, por AIC). Este script repite el LISA con
k = 5, con el mismo procedimiento que la etapa 2: Moran local del NBI, matriz k-NN de centroides
estandarizada por filas, 9999 permutaciones condicionales con semilla fija, alternativa direccional
y corrección FDR de Benjamini-Hochberg (q < 0,05). Compara la clasificación con la de k = 6.

Si se pasa --etapa2, comprueba que el conteo con k = 5 coincide con la fila k = 5 de T9.

Salida: etapa12_tablas.xlsx; fig_lisa_fdr_k5.png
"""
import argparse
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
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("base_csv"); ap.add_argument("cent_csv"); ap.add_argument("geojson"); ap.add_argument("out")
ap.add_argument("--etapa2", default=None)
a = ap.parse_args()
out = a.out.rstrip("/")

SEMILLA, PERMUTACIONES, ALFA = 20261113, 9999, 0.05     # mismos valores que la etapa 2
K_MODELO, K_LISA = 5, 6
CRS_AEQD = "+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs"
TINTA, GRIS = "#222222", "#6b6b6b"
CUAD = {1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"}   # q de esda (geoda_quads=False)
ORDEN = ["Alto-Alto", "Bajo-Bajo", "Alto-Bajo", "Bajo-Alto", "No significativo"]
COL = {"Alto-Alto": "#d7191c", "Bajo-Bajo": "#2c7bb6", "Alto-Bajo": "#fdae61", "Bajo-Alto": "#abd9e9",
       "No significativo": "#e6e6e6"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

df = pd.read_csv(a.base_csv, dtype={"codigo_ine": str})
cent = pd.read_csv(a.cent_csv, dtype={"codigo_ine": str})
df = df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(df) == 343
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
y = df.NBI.to_numpy()


def lisa(k):
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    lm = esda.Moran_Local(y, w, permutations=PERMUTACIONES, seed=SEMILLA, n_jobs=1, alternative="directed")
    rech, q, _, _ = multipletests(lm.p_sim, alpha=ALFA, method="fdr_bh")
    cat = np.where(rech, pd.Series(lm.q).map(CUAD).to_numpy(), "No significativo")
    return w, lm, q, cat


w5, lm5, q5, c5 = lisa(K_MODELO)
_, _, _, c6 = lisa(K_LISA)

t_res = pd.DataFrame({"Categoría": ORDEN,
                      f"k = {K_LISA} (Capítulo IV)": [int((c6 == c).sum()) for c in ORDEN],
                      f"k = {K_MODELO} (modelo final)": [int((c5 == c).sum()) for c in ORDEN]})
t_cruce = pd.crosstab(pd.Series(c6, name=f"Categoría con k = {K_LISA}"),
                      pd.Series(c5, name=f"Categoría con k = {K_MODELO}")).reindex(index=ORDEN, columns=ORDEN, fill_value=0)
sig6 = c6 != "No significativo"
indic = pd.DataFrame([
    {"Indicador": f"Significativos con k = {K_LISA}", "Valor": int(sig6.sum())},
    {"Indicador": f"Significativos con k = {K_MODELO}", "Valor": int((c5 != 'No significativo').sum())},
    {"Indicador": f"Significativos con k = {K_LISA} que conservan su categoría con k = {K_MODELO}", "Valor": int((c5[sig6] == c6[sig6]).sum())},
    {"Indicador": f"% de los significativos con k = {K_LISA} que se mantienen", "Valor": 100 * np.mean(c5[sig6] == c6[sig6])},
    {"Indicador": "% de los 343 municipios con la misma categoría", "Valor": 100 * np.mean(c5 == c6)},
    {"Indicador": f"Significativos solo con k = {K_MODELO}", "Valor": int(((c5 != 'No significativo') & ~sig6).sum())},
])
t_mun = pd.DataFrame({"codigo_ine": df.codigo_ine, "Departamento": df.Departamento, "Municipio/TIOC": df["Municipio/TIOC"],
                      "NBI": y, "Rezago espacial del NBI (k = 5)": w5.sparse @ y, "Ii": lm5.Is,
                      "p (permutaciones)": lm5.p_sim, "q (FDR B-H)": q5,
                      f"Categoría con k = {K_MODELO}": c5, f"Categoría con k = {K_LISA}": c6})
t_cambios = t_mun[t_mun[f"Categoría con k = {K_MODELO}"] != t_mun[f"Categoría con k = {K_LISA}"]].sort_values(
    ["Departamento", "Municipio/TIOC"])

if a.etapa2:
    t9 = pd.read_excel(a.etapa2, sheet_name="T9_LISA_sensibilidad_k")
    f9 = t9[t9.k == K_MODELO].iloc[0]
    assert all(int(f9[c]) == int((c5 == c).sum()) for c in ORDEN)
    assert abs(f9["% igual que k = 6"] - 100 * np.mean(c5 == c6)) < 1e-9
    print("Verificado: el LISA con k = 5 reproduce la fila k = 5 de T9 (etapa 2)")

with pd.ExcelWriter(f"{out}/etapa12_tablas.xlsx", engine="openpyxl") as xw:
    t_res.to_excel(xw, sheet_name="T_resumen_k5_k6", index=False)
    t_cruce.to_excel(xw, sheet_name="T_cruce_k6_k5")
    indic.to_excel(xw, sheet_name="T_indicadores", index=False)
    t_cambios.to_excel(xw, sheet_name="T_municipios_que_cambian", index=False)
    t_mun.to_excel(xw, sheet_name="T_LISA_municipios_k5", index=False)

# Mapa con el mismo diseño que fig7 de la etapa 2
g = gpd.read_file(a.geojson)[["codigo_ine", "geometry"]].to_crs(CRS_AEQD)
g = g.merge(t_mun[["codigo_ine", "Categoría con k = 5"]], on="codigo_ine", how="left", validate="one_to_one")
assert len(g) == 343 and g["Categoría con k = 5"].notna().all()
g["dep"] = g.codigo_ine.str[:2]
dep = g.dissolve("dep").geometry.buffer(1500).buffer(-1500)
NOMBRES_DEP = {"01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
               "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando"}
fig, ax = plt.subplots(figsize=(7.4, 8.3))
g.plot(ax=ax, color=g["Categoría con k = 5"].map(COL), edgecolor="white", linewidth=0.2)
dep.boundary.plot(ax=ax, color="#333333", linewidth=0.7)
for cod, geom in dep.items():
    p = geom.representative_point()
    ax.annotate(NOMBRES_DEP[cod], (p.x, p.y), ha="center", va="center", fontsize=8.5, color=TINTA,
                path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
handles = [Patch(facecolor=COL[c], edgecolor="#999999", linewidth=0.4,
                 label=f"{c}  (n = {int((g['Categoría con k = 5'] == c).sum())})") for c in ORDEN]
ax.legend(handles=handles, title="Clústeres LISA del NBI\n(k = 5; FDR, q < 0,05)", loc="upper right",
          frameon=False, fontsize=8.5, title_fontsize=9, alignment="left")
ax.set_axis_off(); ax.set_aspect("equal")
fig.text(0.5, 0.012, "Moran local del NBI 2024; matriz de 5 vecinos más cercanos (centroides), estandarizada por filas; "
         f"{PERMUTACIONES} permutaciones condicionales;\nFDR de Benjamini-Hochberg. Proyección azimutal equidistante "
         "centrada en Bolivia. Límites: Lab TecnoSocial (2026).", ha="center", fontsize=6.5, color=GRIS, linespacing=1.4)
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.05)
fig.savefig(f"{out}/fig_lisa_fdr_k5.png", dpi=300, facecolor="white")
plt.close(fig)

print(t_res.to_string(index=False)); print(t_cruce); print(indic.round(2).to_string(index=False))
print(t_cambios[["Departamento", "Municipio/TIOC", "NBI", "Categoría con k = 6", "Categoría con k = 5"]].to_string(index=False))
