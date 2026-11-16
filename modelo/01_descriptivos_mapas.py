# -*- coding: utf-8 -*-
"""
01_descriptivos_mapas.py  -  Etapa 1: estadísticos descriptivos y mapas

Uso:
    python 01_descriptivos_mapas.py <base_analisis_343.csv> <municipios_simplificado.geojson> <carpeta_salida>

Salidas:
    etapa1_tablas.xlsx              Tablas 1 a 5 (una hoja por tabla)
    fig1_mapa_nbi.png               Mapa del NBI municipal 2024
    fig2_mapas_explicativas.png     Mapas de las cinco variables explicativas
    fig3_distribuciones.png         Histogramas de las variables tal como entran al modelo
    fig4_dispersion_nbi.png         NBI frente a cada variable explicativa

Variables aprobadas del modelo: NBI ~ log(viirs_media_anual) + ndvi + mndwi + TO + log(wc_pct).
Este script solo describe; no estima ningún modelo.
"""
import sys
import warnings

import geopandas as gpd
import mapclassify as mc
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from scipy import stats

warnings.filterwarnings("ignore", category=UserWarning)
base_csv, geojson, out = sys.argv[1], sys.argv[2], sys.argv[3].rstrip("/")

# Proyección de trabajo: la misma de centroides_municipios.csv (metros)
CRS_AEQD = "+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs"
TINTA, GRIS, BORDE = "#222222", "#6b6b6b", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
                     "axes.labelcolor": TINTA, "xtick.color": GRIS, "ytick.color": GRIS,
                     "axes.spines.top": False, "axes.spines.right": False})


def es(x, d=1):
    """Número con coma decimal (formato en español)."""
    return f"{x:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------ datos
df = pd.read_csv(base_csv, dtype={"codigo_ine": str})
assert len(df) == 343 and df.codigo_ine.is_unique
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
df["ln_dw"] = np.log(df.dw_pct)
df["asinh_viirs_d"] = np.arcsinh(df.viirs_anual_masked)
df["ln_viirs_a"] = np.log(df.viirs_avg_rad_max)

ETIQ = {
    "NBI": "NBI 2024 (% de población pobre)",
    "ln_viirs": "ln VIIRS, media anual 2023",
    "ndvi": "NDVI, media anual 2023",
    "mndwi": "MNDWI, media anual 2023",
    "TO": "Tasa de ocupación 2024 (%)",
    "ln_wc": "ln cobertura construida WorldCover 2021",
    "viirs_media_anual": "VIIRS, media anual 2023 (nW/cm²/sr)",
    "wc_pct": "Cobertura construida WorldCover 2021 (% del área)",
    "dw_pct": "Cobertura construida Dynamic World 2023 (% del área)",
    "ln_dw": "ln cobertura construida Dynamic World 2023",
    "viirs_anual_masked": "VIIRS VNL V2.2 enmascarado 2023 (nW/cm²/sr)",
    "asinh_viirs_d": "asinh VIIRS enmascarado",
    "viirs_avg_rad_max": "VIIRS, máximo anual por píxel 2023 (nW/cm²/sr)",
    "ln_viirs_a": "ln VIIRS, máximo anual por píxel",
    "modis_auo": "MODIS MCD12Q1, fracción urbana (reemplazada)",
    "Población total": "Población total 2024 (habitantes)",
    "area_km2": "Superficie (km²)",
}
BLOQUES = [
    ("A. Modelo principal (como entran)", ["NBI", "ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]),
    ("B. En unidades originales", ["viirs_media_anual", "wc_pct"]),
    ("C. Robustez (Etapa 5)", ["dw_pct", "ln_dw", "viirs_anual_masked", "asinh_viirs_d"]),
    ("D. Contexto y variables descartadas", ["Población total", "area_km2", "viirs_avg_rad_max",
                                             "ln_viirs_a", "modis_auo"]),
]
MODELO = BLOQUES[0][1]

# ------------------------------------------------------------------ Tabla 1
filas = []
for bloque, variables in BLOQUES:
    for v in variables:
        s = df[v]
        filas.append({"Bloque": bloque, "Variable": v, "Descripción": ETIQ[v], "n": int(s.count()),
                      "Media": s.mean(), "Desv. estándar": s.std(ddof=1), "Mínimo": s.min(),
                      "P25": s.quantile(.25), "Mediana": s.median(), "P75": s.quantile(.75),
                      "Máximo": s.max(), "Asimetría": stats.skew(s, bias=False),
                      "Curtosis (exceso)": stats.kurtosis(s, bias=False),
                      "Ceros": int((s == 0).sum())})
t1 = pd.DataFrame(filas)

# ------------------------------------------------------------------ Tabla 2: NBI por departamento
ORDEN = ["CHUQUISACA", "LA PAZ", "COCHABAMBA", "ORURO", "POTOSÍ", "TARIJA", "SANTA CRUZ", "BENI", "PANDO"]


def resumen(g):
    return pd.Series({"Municipios": len(g), "NBI medio": g.NBI.mean(), "Mediana": g.NBI.median(),
                      "Desv. estándar": g.NBI.std(ddof=1), "Mínimo": g.NBI.min(), "Máximo": g.NBI.max(),
                      "NBI ponderado por población": np.average(g.NBI, weights=g["Población total"]),
                      "Municipios con NBI ≥ 60 %": int((g.NBI >= 60).sum()),
                      "Población total": g["Población total"].sum()})


t2 = pd.concat([df.groupby("Departamento")[df.columns].apply(resumen).loc[ORDEN],
                resumen(df).to_frame("BOLIVIA").T]).reset_index(names="Departamento")

# ------------------------------------------------------------------ Tabla 3: correlaciones
t3p = df[MODELO].corr(method="pearson")
t3s = df[MODELO].corr(method="spearman")

# ------------------------------------------------------------------ Tabla 4: extremos del NBI
cols = ["codigo_ine", "Departamento", "Municipio/TIOC", "NBI", "Población total"]
t4 = pd.concat([df.nlargest(10, "NBI")[cols].assign(Grupo="10 más altos"),
                df.nsmallest(10, "NBI")[cols].assign(Grupo="10 más bajos")])

# ------------------------------------------------------------------ clases de los mapas
# Cortes definidos (redondos) y declarados; en VIIRS y construido son geométricos por la asimetría.
MAPAS = {
    "NBI": dict(col="NBI", cortes=[20, 40, 60, 80], cmap="YlOrRd", d=0, titulo="NBI 2024\n(% de población pobre)"),
    "viirs": dict(col="viirs_media_anual", cortes=[0.30, 0.35, 0.50, 1, 5], cmap="YlOrBr", d=2,
                  titulo="Luminosidad nocturna VIIRS\nmedia anual 2023 (nW/cm²/sr)"),
    "ndvi": dict(col="ndvi", cortes=[0.15, 0.30, 0.45, 0.60], cmap="YlGn", d=2,
                 titulo="NDVI\nmedia anual 2023"),
    "mndwi": dict(col="mndwi", cortes=[-0.40, -0.35, -0.30, -0.25], cmap="PuBu", d=2,
                  titulo="MNDWI\nmedia anual 2023"),
    "TO": dict(col="TO", cortes=[70, 75, 80, 85], cmap="BuPu", d=0, titulo="Tasa de ocupación 2024\n(% de la PET)"),
    "wc": dict(col="wc_pct", cortes=[0.03, 0.1, 0.3, 1, 3], cmap="RdPu", d=2,
               titulo="Cobertura construida\nWorldCover 2021 (% del área)"),
}


def clasificar(valores, cortes):
    return np.digitize(valores, cortes, right=False)  # clase i: cortes[i-1] <= x < cortes[i]


def rotulos(cortes, d):
    r = [f"Menos de {es(cortes[0], d)}"]
    r += [f"{es(a, d)} a menos de {es(b, d)}" for a, b in zip(cortes[:-1], cortes[1:])]
    return r + [f"{es(cortes[-1], d)} o más"]


filas = []
for k, m in MAPAS.items():
    cl = clasificar(df[m["col"]].values, m["cortes"])
    for i, r in enumerate(rotulos(m["cortes"], m["d"])):
        filas.append({"Mapa": m["titulo"].replace("\n", " "), "Clase": r, "Municipios": int((cl == i).sum())})
t5 = pd.DataFrame(filas)

# Sensibilidad de la clasificación del NBI: ¿cambia el patrón con otros esquemas?
cl_def = clasificar(df.NBI.values, MAPAS["NBI"]["cortes"])
sens = []
for nombre, esquema in [("Quintiles", mc.Quantiles(df.NBI, k=5)), ("Fisher-Jenks", mc.FisherJenks(df.NBI, k=5))]:
    dif = np.abs(esquema.yb - cl_def)
    sens.append({"Esquema alternativo": nombre, "Cortes": ", ".join(es(b) for b in esquema.bins[:-1]),
                 "Misma clase (%)": 100 * (dif == 0).mean(), "Difiere en 1 clase (%)": 100 * (dif == 1).mean(),
                 "Difiere en 2 o más (%)": 100 * (dif >= 2).mean(),
                 "Spearman entre clases": stats.spearmanr(esquema.yb, cl_def)[0]})
t5b = pd.DataFrame(sens)

with pd.ExcelWriter(f"{out}/etapa1_tablas.xlsx", engine="openpyxl") as xw:
    t1.to_excel(xw, "T1_descriptivos", index=False)
    t2.to_excel(xw, "T2_NBI_departamento", index=False)
    t3p.to_excel(xw, "T3a_Pearson")
    t3s.to_excel(xw, "T3b_Spearman")
    t4.to_excel(xw, "T4_extremos_NBI", index=False)
    t5.to_excel(xw, "T5_clases_mapas", index=False)
    t5b.to_excel(xw, "T5b_sensibilidad_NBI", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", lambda x: f"{x:,.3f}")
print("== Tabla 1 ==\n", t1.drop(columns=["Bloque", "Descripción"]).to_string(index=False))
print("\n== Tabla 2 ==\n", t2.to_string(index=False))
print("\n== Tabla 3a Pearson ==\n", t3p.to_string(), "\n\n== Tabla 3b Spearman ==\n", t3s.to_string())
print("\n== Tabla 4 ==\n", t4.to_string(index=False))
print("\n== Tabla 5 ==\n", t5.to_string(index=False), "\n", t5b.to_string(index=False))

# ------------------------------------------------------------------ geometrías
g = gpd.read_file(geojson)[["codigo_ine", "geometry"]].to_crs(CRS_AEQD)
g = g.merge(df, on="codigo_ine", how="left", validate="one_to_one")
assert len(g) == 343 and g.NBI.notna().all()
# Contorno departamental: unión con cierre de 1,5 km para absorber las rendijas de la simplificación
g["dep"] = g.codigo_ine.str[:2]
dep = g.dissolve("dep").geometry.buffer(1500).buffer(-1500)
NOMBRES_DEP = {"01": "Chuquisaca", "02": "La Paz", "03": "Cochabamba", "04": "Oruro", "05": "Potosí",
               "06": "Tarija", "07": "Santa Cruz", "08": "Beni", "09": "Pando"}


def dibujar(ax, m, etiquetas_dep=True, leyenda_kw=None, fs=8):
    cortes = m["cortes"]
    k = len(cortes) + 1
    colores = [matplotlib.colormaps[m["cmap"]](x) for x in np.linspace(0.08, 0.95, k)]
    g.assign(_c=clasificar(g[m["col"]].values, cortes)).plot(
        ax=ax, column="_c", cmap=ListedColormap(colores), norm=BoundaryNorm(np.arange(-.5, k), k),
        edgecolor=BORDE, linewidth=0.2)
    dep.boundary.plot(ax=ax, color="#333333", linewidth=0.7)
    if etiquetas_dep:
        for cod, geom in dep.items():
            p = geom.representative_point()
            ax.annotate(NOMBRES_DEP[cod], (p.x, p.y), ha="center", va="center", fontsize=fs, color=TINTA,
                        path_effects=[matplotlib.patheffects.withStroke(linewidth=2.2, foreground="white")])
    cuenta = np.bincount(clasificar(g[m["col"]].values, cortes), minlength=k)
    handles = [Patch(facecolor=c, edgecolor="#999999", linewidth=0.4, label=f"{r}  (n = {n})")
               for c, r, n in zip(colores, rotulos(cortes, m["d"]), cuenta)]
    kw = dict(loc="upper right", frameon=False, fontsize=fs, title_fontsize=fs + 0.5, alignment="left")
    kw.update(leyenda_kw or {})
    ax.legend(handles=handles, title=m["titulo"], **kw)
    ax.set_axis_off()
    ax.set_aspect("equal")


def escala_y_norte(ax, km=300, fs=7.5):
    x0, y0, x1, y1 = g.total_bounds
    xb, yb = x0 + 0.03 * (x1 - x0), y0 + 0.02 * (y1 - y0)
    for i, c in enumerate(["#333333", "#ffffff", "#333333"]):
        ax.add_patch(plt.Rectangle((xb + i * km * 1e3 / 3, yb), km * 1e3 / 3, 9e3, facecolor=c,
                                   edgecolor="#333333", linewidth=0.5))
    for i in range(4):
        ax.text(xb + i * km * 1e3 / 3 - (14e3 if i == 3 else 0), yb + 16e3, f"{int(i * km / 3)}" + (" km" if i == 3 else ""),
                ha="center" if i < 3 else "left", va="bottom", fontsize=fs, color=TINTA)
    xn, yn = x0 + 0.05 * (x1 - x0), y0 + 0.17 * (y1 - y0)
    ax.annotate("N", xy=(xn, yn + 75e3), xytext=(xn, yn), ha="center", va="center", fontsize=fs + 1.5, color=TINTA,
                arrowprops=dict(arrowstyle="-|>", color="#333333", linewidth=1))


import matplotlib.patheffects  # noqa: E402

NOTA = ("Proyección azimutal equidistante centrada en Bolivia (lat −16,5°, lon −64,5°). "
        "Límites municipales: Lab TecnoSocial (2026), CPV-2024, simplificados a 700 m.")

# ------------------------------------------------------------------ Figura 1: NBI
fig, ax = plt.subplots(figsize=(7.4, 8.3))
dibujar(ax, MAPAS["NBI"], leyenda_kw=dict(bbox_to_anchor=(1.0, 1.0)), fs=8.5)
escala_y_norte(ax)
fig.text(0.5, 0.012, NOTA, ha="center", fontsize=6.5, color=GRIS)
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.03)
fig.savefig(f"{out}/fig1_mapa_nbi.png", dpi=300, facecolor="white")
plt.close(fig)

# ------------------------------------------------------------------ Figura 2: explicativas
fig, axs = plt.subplots(2, 3, figsize=(11.5, 9.2))
for ax, k in zip(axs.ravel(), ["viirs", "ndvi", "mndwi", "TO", "wc"]):
    dibujar(ax, MAPAS[k], etiquetas_dep=False, fs=6.6,
            leyenda_kw=dict(bbox_to_anchor=(1.03, 1.02), handlelength=1.2, labelspacing=0.3))
escala_y_norte(axs[0, 0], fs=6.5)
axn = axs[1, 2]
axn.set_axis_off()
axn.text(0.02, 0.92, "Notas", fontsize=9, color=TINTA, weight="bold", va="top")
axn.text(0.02, 0.84,
         "Cada mapa usa su propia escala y cortes definidos\n(no comparables entre paneles).\n\n"
         "VIIRS y cobertura construida entran al modelo en\nlogaritmo; aquí se muestran en unidades originales\n"
         "con cortes geométricos por su fuerte asimetría.\n\n"
         "MNDWI: los valores más altos del suroeste\ncorresponden a salares (costra salina), no a agua.\n\n"
         "n = municipios por clase (total 343).\nLínea gruesa: límite departamental.\n\n"
         "Fuentes: Suomi NPP VIIRS DNB, Sentinel-2,\nESA WorldCover v200 (vía Earth Engine)\ne INE, Censo 2024.",
         fontsize=7.6, color=GRIS, va="top", linespacing=1.35)
fig.text(0.5, 0.01, NOTA, ha="center", fontsize=6.5, color=GRIS)
fig.subplots_adjust(left=0.0, right=0.995, top=0.995, bottom=0.03, wspace=0.0, hspace=0.02)
fig.savefig(f"{out}/fig2_mapas_explicativas.png", dpi=300, facecolor="white")
plt.close(fig)

# ------------------------------------------------------------------ Figura 3: distribuciones
coma = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
AZUL = "#3b6ea5"
fig, axs = plt.subplots(2, 3, figsize=(10, 5.6))
for ax, v in zip(axs.ravel(), MODELO):
    ax.hist(df[v], bins=30, color=AZUL, edgecolor="white", linewidth=0.6)
    ax.axvline(df[v].mean(), color=TINTA, linewidth=1, linestyle="--")
    ax.set_title(ETIQ[v], fontsize=9, loc="left", color=TINTA)
    ax.text(0.98, 0.95, f"media {es(df[v].mean(), 2)}\nasimetría {es(stats.skew(df[v], bias=False), 2)}",
            transform=ax.transAxes, ha="right", va="top", fontsize=8, color=GRIS)
    ax.xaxis.set_major_formatter(coma)
    ax.set_ylabel("Municipios" if v in ("NBI", "mndwi") else "")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(f"{out}/fig3_distribuciones.png", dpi=300, facecolor="white")
plt.close(fig)

# ------------------------------------------------------------------ Figura 4: NBI vs explicativas
fig, axs = plt.subplots(2, 3, figsize=(10, 6))
for ax, v in zip(axs.ravel(), MODELO[1:]):
    ax.scatter(df[v], df.NBI, s=11, color=AZUL, alpha=0.55, edgecolor="none")
    b, a = np.polyfit(df[v], df.NBI, 1)
    xs = np.array([df[v].min(), df[v].max()])
    ax.plot(xs, a + b * xs, color=TINTA, linewidth=1.2)
    r, rs = df[v].corr(df.NBI), stats.spearmanr(df[v], df.NBI)[0]
    ax.set_title(f"r = {es(r, 2)}   ρ de Spearman = {es(rs, 2)}", fontsize=8.5, loc="left", color=GRIS)
    ax.set_xlabel(ETIQ[v])
    ax.set_ylabel("NBI 2024 (%)" if v in ("ln_viirs", "TO") else "")
    ax.set_ylim(0, 100)
    ax.xaxis.set_major_formatter(coma)
    ax.grid(color="#ececec", linewidth=0.6)
    ax.set_axisbelow(True)
axs[1, 2].set_axis_off()
axs[1, 2].text(0.0, 0.9, "Cada punto es un municipio (n = 343).\nLínea: ajuste lineal simple, solo descriptivo\n"
               "(sin controles ni estructura espacial).", fontsize=8, color=GRIS, va="top", linespacing=1.4)
fig.tight_layout()
fig.savefig(f"{out}/fig4_dispersion_nbi.png", dpi=300, facecolor="white")
plt.close(fig)

# ------------------------------------------------------------------ Figuras individuales (resolución completa)
# Cada panel de las figuras 2, 3 y 4 también se guarda por separado para insertarlo en Word sin pérdida.
NOTA_MAPA = {
    "viirs": "Cortes geométricos por la fuerte asimetría; en el modelo la variable entra en logaritmo.",
    "ndvi": "",
    "mndwi": "Los valores más altos del suroeste corresponden a salares (costra salina), no a cuerpos de agua.",
    "TO": "Tasa de ocupación = ocupados / población en edad de trabajar (14 años o más) × 100.",
    "wc": "Cortes geométricos por la fuerte asimetría; en el modelo la variable entra en logaritmo.",
}
NOMBRE_MAPA = {"viirs": "fig2a_mapa_viirs", "ndvi": "fig2b_mapa_ndvi", "mndwi": "fig2c_mapa_mndwi",
               "TO": "fig2d_mapa_tasa_ocupacion", "wc": "fig2e_mapa_construido_worldcover"}
for k, nombre in NOMBRE_MAPA.items():
    fig, ax = plt.subplots(figsize=(7.4, 8.3))
    dibujar(ax, MAPAS[k], leyenda_kw=dict(bbox_to_anchor=(1.0, 1.0)), fs=8.5)
    escala_y_norte(ax)
    pie = (NOTA_MAPA[k] + "\n" if NOTA_MAPA[k] else "") + NOTA
    fig.text(0.5, 0.012, pie, ha="center", fontsize=6.5, color=GRIS, linespacing=1.4)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.045)
    fig.savefig(f"{out}/{nombre}.png", dpi=300, facecolor="white")
    plt.close(fig)

SUF = {"NBI": "nbi", "ln_viirs": "ln_viirs", "ndvi": "ndvi", "mndwi": "mndwi", "TO": "tasa_ocupacion",
       "ln_wc": "ln_construido_worldcover"}
for letra, v in zip("abcdef", MODELO):
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    ax.hist(df[v], bins=30, color=AZUL, edgecolor="white", linewidth=0.6)
    ax.axvline(df[v].mean(), color=TINTA, linewidth=1, linestyle="--")
    ax.text(0.98, 0.95, f"media {es(df[v].mean(), 2)}\nasimetría {es(stats.skew(df[v], bias=False), 2)}",
            transform=ax.transAxes, ha="right", va="top", fontsize=8.5, color=GRIS)
    ax.set_xlabel(ETIQ[v])
    ax.set_ylabel("Municipios")
    ax.xaxis.set_major_formatter(coma)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(f"{out}/fig3{letra}_histograma_{SUF[v]}.png", dpi=300, facecolor="white")
    plt.close(fig)

for letra, v in zip("abcde", MODELO[1:]):
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.scatter(df[v], df.NBI, s=12, color=AZUL, alpha=0.55, edgecolor="none")
    b, a = np.polyfit(df[v], df.NBI, 1)
    xs = np.array([df[v].min(), df[v].max()])
    ax.plot(xs, a + b * xs, color=TINTA, linewidth=1.2)
    r, rs = df[v].corr(df.NBI), stats.spearmanr(df[v], df.NBI)[0]
    ax.text(0.98, 0.97, f"r = {es(r, 2)}\nρ de Spearman = {es(rs, 2)}", transform=ax.transAxes,
            ha="right", va="top", fontsize=8.5, color=GRIS)
    ax.set_xlabel(ETIQ[v])
    ax.set_ylabel("NBI 2024 (%)")
    ax.set_ylim(0, 100)
    ax.xaxis.set_major_formatter(coma)
    ax.grid(color="#ececec", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(f"{out}/fig4{letra}_dispersion_nbi_{SUF[v]}.png", dpi=300, facecolor="white")
    plt.close(fig)

# ------------------------------------------------------------------ control: 3 municipios, valor y clase
print("\n== Control de clases (valor -> rótulo) ==")
for cod in ["030905", "040103", "070101"]:
    f = df[df.codigo_ine == cod].iloc[0]
    print(f["Municipio/TIOC"], {k: (round(float(f[m["col"]]), 3),
                                    rotulos(m["cortes"], m["d"])[clasificar([f[m["col"]]], m["cortes"])[0]])
                                for k, m in MAPAS.items()})
