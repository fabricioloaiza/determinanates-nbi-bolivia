# -*- coding: utf-8 -*-
"""
08_cifras_complementarias.py  -  Cifras citadas en estado_modelo.md que no estaban en ninguna tabla

Uso:
    python 08_cifras_complementarias.py <base_analisis_343.csv> <centroides_municipios.csv>
        <vecinos_reina.csv> <altitud_srtm.csv> <asalarizacion_censo2024.csv> <carpeta_salida>

Recalcula desde los datos cada cifra que el texto de la tesis puede citar y que antes solo figuraba en las
notas, y la compara con el valor anotado en estado_modelo.md (columna «Coincide»). No estima modelos
nuevos: repite cálculos ya hechos en las etapas 1 a 7.

Salida: cifras_complementarias.xlsx
  - C1_cifras: una fila por cifra (etapa, tema, cifra, valor, valor anotado, coincide, cómo se calcula).
  - C2_VIF_altitud, C3_NBI_fuera_rango, C4_TO_por_cuartil, C5_ASAL_extremos, C6_NDVI_grupos: tablas de apoyo.
"""
import argparse
import warnings

import numpy as np
import pandas as pd
import spreg
from libpysal.weights import KNN
from scipy import stats
from spreg.diagnostics import condition_index
from statsmodels.stats.outliers_influence import variance_inflation_factor

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
for x in ("base", "centroides", "reina", "altitud", "asal", "salida"):
    ap.add_argument(x)
ap.add_argument("--etapa2", help="etapa2_tablas.xlsx (para la estabilidad del LISA, hoja T8)")
a = ap.parse_args()
out = a.salida.rstrip("/")

df = pd.read_csv(a.base, dtype={"codigo_ine": str})
cent = pd.read_csv(a.centroides, dtype={"codigo_ine": str})
alt = pd.read_csv(a.altitud, dtype={"codigo_ine": str})
asal = pd.read_csv(a.asal, dtype={"codigo_ine": str})
reina = pd.read_csv(a.reina, dtype={"codigo_ine": str, "vecino": str})
df = (df.merge(cent[["codigo_ine", "x_aeqd_m", "y_aeqd_m"]], on="codigo_ine", validate="one_to_one")
        .merge(alt[["codigo_ine", "elev_media_m", "pct_sobre_3000"]], on="codigo_ine", validate="one_to_one")
        .merge(asal.drop(columns=["nombre_dep", "nombre_prov", "nombre_mun"]), on="codigo_ine", validate="one_to_one"))
assert len(df) == 343
df["ln_viirs"] = np.log(df.viirs_media_anual)
df["ln_wc"] = np.log(df.wc_pct)
df["elev_media_km"] = df.elev_media_m / 1000
XV = ["ln_viirs", "ndvi", "mndwi", "TO", "ln_wc"]
NOM = "Municipio/TIOC"

filas = []


def cifra(etapa, tema, nombre, valor, anotado=None, dec=2, calculo=""):
    coincide = "—" if anotado is None else ("sí" if round(float(valor), dec) == round(float(anotado), dec) else "NO")
    filas.append({"Etapa": etapa, "Tema": tema, "Cifra": nombre, "Valor": valor, "Valor en estado_modelo.md": anotado,
                  "Coincide (redondeado)": coincide, "Cómo se calcula": calculo})


# ------------------------------------------------------------------ Etapa 1: VIIRS concentrado en el fondo
bajo = df.viirs_media_anual < 0.35
lv = df.ln_viirs
dev2 = ((lv - lv.mean()) ** 2).sort_values(ascending=False)
rho, p = stats.spearmanr(lv[bajo], df.NBI[bajo])
T = "VIIRS concentrado en el fondo del sensor"
cifra(1, T, "Municipios con VIIRS media anual < 0,35 nW/cm²/sr", int(bajo.sum()), 193, 0, "conteo")  # antes 205 (VIIRS sin máscara)
cifra(1, T, "DE de ln VIIRS en ese grupo", lv[bajo].std(), 0.069, 3, "desviación estándar muestral")  # antes 0,098 (VIIRS sin máscara)
cifra(1, T, "DE de ln VIIRS en los 343", lv.std(), 0.721, 3, "desviación estándar muestral")  # antes 0,728 (VIIRS sin máscara)
cifra(1, T, "% de la suma de cuadrados de ln VIIRS que aportan los 20 municipios más extremos",
      100 * dev2.head(20).sum() / dev2.sum(), 75.4, 1, "Σ(x − media)² de los 20 mayores / Σ total")  # antes 74,9 (VIIRS sin máscara)
cifra(1, T, "Ídem, 10 municipios más extremos", 100 * dev2.head(10).sum() / dev2.sum(), 57.0, 1, "")  # antes 56,5 (VIIRS sin máscara)
cifra(1, T, "Spearman ln VIIRS–NBI dentro del grupo < 0,35", rho, -0.25, 2, "")  # antes -0,18 (VIIRS sin máscara)
cifra(1, T, "p de esa correlación", p, 0.001, 3, "")  # antes 0,009 (VIIRS sin máscara)

# ------------------------------------------------------------------ Etapa 1: asinh del VIIRS enmascarado según escala
T = "asinh(VIIRS enmascarado) según la escala"
for esc, nota in ((1, -0.467), (10, -0.547), (100, -0.549), (1000, -0.529)):
    cifra(1, T, f"Pearson NBI–asinh(VIIRS enmascarado ×{esc})", np.corrcoef(np.arcsinh(esc * df.viirs_anual_masked),
                                                                            df.NBI)[0, 1], nota, 3, "")
cifra(1, T, "Spearman (igual en todas las escalas)", stats.spearmanr(df.viirs_anual_masked, df.NBI)[0], -0.481, 3,
      "asinh es monótona: el orden no cambia")
cifra(1, T, "% de municipios en la zona casi lineal (asinh(x) ≥ 0,95x), escala ×1",
      100 * np.mean(np.arcsinh(df.viirs_anual_masked) >= 0.95 * df.viirs_anual_masked), 89, 0, "")

# ------------------------------------------------------------------ Etapa 1: NDVI bimodal
alto = df.ndvi >= 0.35
T = "NDVI bimodal (indicador de región)"
c6 = []
for etq, msk in (("NDVI < 0,35", ~alto), ("NDVI ≥ 0,35", alto)):
    r, pp = stats.spearmanr(df.ndvi[msk], df.NBI[msk])
    c6.append({"Grupo": etq, "Municipios": int(msk.sum()), "NBI medio": df.NBI[msk].mean(),
               "Spearman NDVI–NBI dentro del grupo": r, "p": pp})
c6 = pd.DataFrame(c6)
cifra(1, T, "Municipios con NDVI < 0,35", int((~alto).sum()), 192, 0, "")
cifra(1, T, "Municipios con NDVI ≥ 0,35", int(alto.sum()), 151, 0, "")
cifra(1, T, "Spearman NDVI–NBI, grupo bajo", c6.iloc[0, 3], 0.08, 2, "")
cifra(1, T, "Spearman NDVI–NBI, grupo alto", c6.iloc[1, 3], 0.10, 2, "")
cifra(1, T, "NBI medio, grupo bajo", c6.iloc[0, 2], 55.3, 1, "")
cifra(1, T, "NBI medio, grupo alto", c6.iloc[1, 2], 45.9, 1, "")
por_dep = df.groupby("Departamento").apply(lambda g: (g.ndvi >= 0.35).mean())
cifra(1, T, "Departamentos enteros en el grupo bajo", ", ".join(por_dep[por_dep == 0].index), None, 0, "")
cifra(1, T, "Departamentos enteros en el grupo alto", ", ".join(por_dep[por_dep == 1].index), None, 0, "")

# ------------------------------------------------------------------ Etapa 2: matrices de vecinos
T = "Matrices de vecinos"
grado = reina.groupby("codigo_ine").size().reindex(df.codigo_ine, fill_value=0)
cifra(2, T, "Vecinos promedio por contigüidad tipo reina", grado.mean(), 5.51, 2, "incluye a Coipasa con 0")
cifra(2, T, "Mediana de vecinos tipo reina", grado.median(), 5, 0, "")
xy = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()
d6 = np.sort(np.sqrt(((xy[:, None, :] - xy[None, :, :]) ** 2).sum(-1)), axis=1)[:, 6] / 1000
cifra(2, T, "Municipios cuyo 6.º vecino está a más de 150 km", int((d6 > 150).sum()), 26, 0, "distancia entre centroides")
cifra(2, T, "Distancia máxima al 6.º vecino (km)", d6.max(), 320, 0, df[NOM].iloc[d6.argmax()])
if a.etapa2:
    T = "Estabilidad del LISA según k (derivada de T8)"
    t8 = pd.read_excel(a.etapa2, sheet_name="T8_LISA_municipios_k6", dtype={"codigo_ine": str})
    veces = "Veces con la misma categoría (k = 2 a 15)"
    sig = t8[t8["Categoría con FDR"] != "No significativo"]
    calc = ("cuenta k = 6 (siempre igual a sí mismo); con k = 2 la FDR no detecta clústeres, "
            "así que el máximo posible es 13 de 14")
    cifra(2, T, "Municipios significativos con FDR (k = 6)", len(sig), 75, 0, "")
    cifra(2, T, "De ellos, con la misma categoría en al menos 10 de los 14 valores de k", int((sig[veces] >= 10).sum()),
          61, 0, calc)
    for cat in ("Alto-Alto", "Bajo-Bajo", "Alto-Bajo"):
        s = sig[sig["Categoría con FDR"] == cat]
        cifra(2, T, f"{cat}: con la misma categoría en ≥ 10 de 14 valores de k", int((s[veces] >= 10).sum()), None, 0,
              f"de {len(s)}")

# ------------------------------------------------------------------ Etapa 3: MCO
T = "MCO: colinealidad y forma funcional"
y = df[["NBI"]].to_numpy()
ols = spreg.OLS(y, df[XV].to_numpy())
Xs = df[XV].to_numpy()
Xs = (Xs - Xs.mean(0)) / Xs.std(0)
cifra(3, T, "Número de condición de spreg (con constante)", condition_index(ols), 44.5, 1, "spreg, columnas normalizadas")  # antes 45,0 (VIIRS sin máscara)
cifra(3, T, "Número de condición con variables centradas", np.linalg.cond(Xs), 3.5, 1,
      "sin constante, variables centradas y escaladas")
aj = ols.predy.ravel()
c3 = df.loc[(aj < 0) | (aj > 100), ["codigo_ine", "Departamento", NOM, "NBI"]].assign(**{"NBI ajustado MCO": aj[(aj < 0) | (aj > 100)]})
for _, r in c3.iterrows():
    nota = {"Colcapirhua": -3.2, "Oruro": -0.8}.get(r[NOM])  # antes -3,6 y -1,1 (VIIRS sin máscara)
    cifra(3, T, f"NBI ajustado por MCO, {r[NOM]}", r["NBI ajustado MCO"], nota, 1, "valor ajustado fuera de 0–100")

# ------------------------------------------------------------------ Etapa 5: altitud
T = "Control de altitud (R7)"
cifra(5, T, "Pearson NDVI–altitud media", df.ndvi.corr(df.elev_media_km), -0.893, 3, "")
cifra(5, T, "Spearman NDVI–altitud media", stats.spearmanr(df.ndvi, df.elev_media_km)[0], -0.838, 3, "")


def vifs(xs):
    X = np.column_stack([np.ones(len(df)), df[xs].to_numpy()])
    return {v: variance_inflation_factor(X, j + 1) for j, v in enumerate(xs)}


c2 = pd.DataFrame({"Modelo principal": vifs(XV), "R7a (+ altitud media)": vifs(XV + ["elev_media_km"]),
                   "R7b (+ % del área ≥ 3000 m)": vifs(XV + ["pct_sobre_3000"])}).round(3)
cifra(5, T, "VIF de NDVI, modelo principal", c2.loc["ndvi", "Modelo principal"], 2.5, 1,
      "estado_modelo.md decía 2,5: error del registro (corregido el 16/11/2026); el valor correcto es el de T13")
cifra(5, T, "VIF de NDVI con altitud media (R7a)", c2.loc["ndvi", "R7a (+ altitud media)"], 5.73, 2, "")  # antes 5,72 (VIIRS sin máscara)
cifra(5, T, "VIF de la altitud media (R7a)", c2.loc["elev_media_km", "R7a (+ altitud media)"], 6.65, 2, "")  # antes 6,66 (VIIRS sin máscara)
cifra(5, T, "VIF de NDVI con % ≥ 3000 m (R7b)", c2.loc["ndvi", "R7b (+ % del área ≥ 3000 m)"], None, 2, "")
w5 = KNN.from_array(xy, k=5)
w5.transform = "r"
el_alto = df.codigo_ine == "020105"
for fija in (4000, 3900):
    e = df.elev_media_km.where(~el_alto, fija / 1000)
    m = spreg.GM_Error_Het(y, np.column_stack([df[XV].to_numpy(), e]), w5)
    cifra(5, T, f"NDVI en R7a con El Alto fijado en {fija} m", m.betas[2, 0], {4000: -25.24, 3900: -25.33}[fija], 2,  # antes -25,32 y -25,40 (VIIRS sin máscara)
          f"z = {m.z_stat[2][0]:.2f}; chequeo del dato de El Alto (4216,6 m)")
dentro = stats.spearmanr(df.viirs_anual_masked[bajo], df.NBI[bajo])
cifra(5, "VIIRS enmascarado", "Spearman VIIRS enmascarado–NBI dentro del grupo < 0,35", dentro[0], -0.062, 3,  # antes -0,031 (VIIRS sin máscara)
      f"p = {dentro[1]:.3f}")

# ------------------------------------------------------------------ Etapa 6: TO
T = "Tasa de Ocupación (discusión de la hipótesis 5)"
cifra(6, T, "Pearson TO–ln cobertura construida", df.TO.corr(df.ln_wc), -0.08, 2, "")
cifra(6, T, "Pearson TO–ln VIIRS", df.TO.corr(df.ln_viirs), -0.35, 2, "")  # antes -0,36 (VIIRS sin máscara)
q = pd.qcut(df.ln_wc, 4, labels=["Q1 (menos construido)", "Q2", "Q3", "Q4 (más construido)"])
c4 = df.groupby(q, observed=True).agg(Municipios=("TO", "size"), **{"TO media": ("TO", "mean"),
                                                                     "NBI medio": ("NBI", "mean")}).reset_index()
c4 = c4.rename(columns={"ln_wc": "Cuartil de cobertura construida"})
for (_, r), nota in zip(c4.iterrows(), (74.4, 77.5, 77.8, 73.9)):
    cifra(6, T, f"TO media, {r.iloc[0]}", r["TO media"], nota, 1, "cuartiles de ln WorldCover")

# ------------------------------------------------------------------ Etapa 7: asalarización
T = "Tasa de asalarización"
cifra(7, T, "ASAL media municipal (%)", df.asal_pct.mean(), 24.8, 1, "")
cifra(7, T, "ASAL desviación estándar", df.asal_pct.std(), 12.3, 1, "")
cifra(7, T, "ASAL mínima", df.asal_pct.min(), 6.8, 1, df.loc[df.asal_pct.idxmin(), NOM])
cifra(7, T, "ASAL máxima", df.asal_pct.max(), 58.6, 1, df.loc[df.asal_pct.idxmax(), NOM])
cifra(7, T, "ASAL nacional (suma de los 343)", 100 * df.asalariados.sum() / df.ocupados_con_categoria.sum(), 37.50, 2,
      "coincide con la fila Bolivia del Cuadro 4")
cifra(7, T, "Pearson ASAL–NBI", df.asal_pct.corr(df.NBI), -0.74, 2, "")
cifra(7, T, "Pearson ASAL–TO", df.asal_pct.corr(df.TO), -0.79, 2, "")
cifra(7, T, "Pearson TO–% cuenta propia", df.TO.corr(df.pct_cuenta_propia), 0.78, 2, "")
cifra(7, T, "Pearson TO–% familiar sin remuneración", df.TO.corr(df.pct_familiar_sin_rem), 0.29, 2, "")
cifra(7, T, "% de ocupados sin categoría especificada, media", df.pct_sin_especificar.mean(), 10.6, 1, "")
cifra(7, T, "% sin categoría especificada, máximo", df.pct_sin_especificar.max(), 22.8, 1,
      df.loc[df.pct_sin_especificar.idxmax(), NOM])
cifra(7, T, "Pearson % sin categoría–NBI", df.pct_sin_especificar.corr(df.NBI), 0.72, 2, "")
c5 = pd.concat([df.nsmallest(5, "asal_pct").assign(Grupo="5 más bajos"),
                df.nlargest(5, "asal_pct").assign(Grupo="5 más altos")])[
    ["Grupo", "codigo_ine", "Departamento", NOM, "asal_pct", "NBI", "TO"]]

c1 = pd.DataFrame(filas)
with pd.ExcelWriter(f"{out}/cifras_complementarias.xlsx", engine="openpyxl") as xw:
    c1.to_excel(xw, "C1_cifras", index=False)
    c2.rename(index={"ln_viirs": "ln VIIRS", "ndvi": "NDVI", "mndwi": "MNDWI", "TO": "TO", "ln_wc": "ln construido",
                     "elev_media_km": "Altitud media (km)", "pct_sobre_3000": "% del área ≥ 3000 m"}
              ).to_excel(xw, "C2_VIF_altitud")
    c3.to_excel(xw, "C3_NBI_fuera_rango", index=False)
    c4.to_excel(xw, "C4_TO_por_cuartil", index=False)
    c5.to_excel(xw, "C5_ASAL_extremos", index=False)
    c6.to_excel(xw, "C6_NDVI_grupos", index=False)

pd.set_option("display.width", 250, "display.max_colwidth", 70, "display.max_rows", 200)
print(c1.drop(columns=["Cómo se calcula"]).to_string(index=False))
print("\nNo coinciden:", int((c1["Coincide (redondeado)"] == "NO").sum()))
print(c2.to_string())
