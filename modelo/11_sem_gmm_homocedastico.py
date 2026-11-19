# -*- coding: utf-8 -*-
"""
11_sem_gmm_homocedastico.py  -  Cálculo complementario: SEM por GMM homocedástico frente al principal

Uso:
    python 11_sem_gmm_homocedastico.py <base_analisis_343.csv> <centroides_municipios.csv> <carpeta_salida>

Pregunta: ¿los coeficientes del SEM dependen de la variante del estimador GMM? Se comparan, para
k = 2 a 15 (matriz k-NN estandarizada por filas, la misma de la etapa 4), el estimador principal
(spreg.GM_Error_Het, robusto a heterocedasticidad; Arraiz et al., 2010) y el homocedástico
(spreg.GM_Error; Kelejian y Prucha, 1999), que es el que usa el modelo de referencia (Peñafiel, 2026).

Para cada k y variable se informa el coeficiente y el estadístico z de ambos estimadores, la
diferencia absoluta y relativa de los coeficientes, si coinciden al redondear a dos cifras
significativas y si la decisión al 5 % es la misma. Los coeficientes de GM_Error_Het se comparan
con los de etapa4_tablas.xlsx (T20) para comprobar que se usa la misma matriz.

Salida: etapa11_tablas.xlsx
"""
import sys
import warnings

import numpy as np
import pandas as pd
import spreg
from libpysal.weights import KNN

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
NOMBRES = ["Constante", "ln VIIRS (media anual)", "NDVI", "MNDWI", "Tasa de ocupación",
           "ln cobertura construida (WorldCover)", "λ (error espacial)"]
y = df[["NBI"]].to_numpy()
X = df[XVARS].to_numpy()
coords = df[["x_aeqd_m", "y_aeqd_m"]].to_numpy()


def dos_cifras(a, b):
    """True si a y b coinciden al redondear a dos cifras significativas."""
    f = lambda v: float(f"{v:.2g}")
    return f(a) == f(b)


filas = []
for k in K_RANGO:
    w = KNN.from_array(coords, k=k)
    w.transform = "r"
    het = spreg.GM_Error_Het(y, X, w, name_y="NBI", name_x=XVARS)
    gm = spreg.GM_Error(y, X, w, name_y="NBI", name_x=XVARS)
    for j, nom in enumerate(NOMBRES):
        bh, bg = het.betas[j, 0], gm.betas[j, 0]
        es_lam = j == len(NOMBRES) - 1
        zh, ph = het.z_stat[j] if j < len(het.z_stat) else (np.nan, np.nan)
        # GM_Error (homocedástico) no entrega error estándar para λ
        zg, pg = gm.z_stat[j] if j < len(gm.z_stat) else (np.nan, np.nan)
        filas.append({"k": k, "Variable": nom,
                      "Coeficiente GM_Error_Het": bh, "z GM_Error_Het": zh, "p GM_Error_Het": ph,
                      "Coeficiente GM_Error": bg, "z GM_Error": zg, "p GM_Error": pg,
                      "Diferencia (GM − Het)": bg - bh,
                      "Diferencia relativa (%)": 100 * (bg - bh) / abs(bh),
                      "Coinciden en dos cifras significativas": dos_cifras(bh, bg),
                      "Misma decisión al 5 %": (np.nan if es_lam else bool((ph < 0.05) == (pg < 0.05)))})
t = pd.DataFrame(filas)

# Comprobación: los coeficientes de GM_Error_Het reproducen T20 de la etapa 4 (misma matriz y datos)
try:
    t20 = pd.read_excel(f"{out}/etapa4_tablas.xlsx", sheet_name="T20_coeficientes_por_k")
    m = t.merge(t20[["k", "Variable", "Coeficiente"]], on=["k", "Variable"])
    assert len(m) == 14 * 6 and np.allclose(m["Coeficiente GM_Error_Het"], m["Coeficiente"], atol=1e-8)
    print("Verificado: GM_Error_Het reproduce T20 de la etapa 4 en los 84 coeficientes")
except FileNotFoundError:
    print("Aviso: no se encontró etapa4_tablas.xlsx; se omite la comprobación contra T20")

b = t[t.Variable != "λ (error espacial)"]
resumen = []
for nom, g in b.groupby("Variable", sort=False):
    resumen.append({"Variable": nom,
                    "Máxima diferencia relativa (%)": g["Diferencia relativa (%)"].abs().max(),
                    "k de la máxima diferencia": int(g.k[g["Diferencia relativa (%)"].abs().idxmax()]),
                    "k que coinciden en dos cifras": int(g["Coinciden en dos cifras significativas"].sum()),
                    "k con la misma decisión al 5 %": int(g["Misma decisión al 5 %"].sum()), "de": len(g)})
lam = t[t.Variable == "λ (error espacial)"]
resumen.append({"Variable": "λ (error espacial)",
                "Máxima diferencia relativa (%)": lam["Diferencia relativa (%)"].abs().max(),
                "k de la máxima diferencia": int(lam.k[lam["Diferencia relativa (%)"].abs().idxmax()]),
                "k que coinciden en dos cifras": int(lam["Coinciden en dos cifras significativas"].sum()),
                "k con la misma decisión al 5 %": np.nan, "de": len(lam)})
r = pd.DataFrame(resumen)

with pd.ExcelWriter(f"{out}/etapa11_tablas.xlsx", engine="openpyxl") as xw:
    t.to_excel(xw, sheet_name="T_comparacion_por_k", index=False)
    r.to_excel(xw, sheet_name="T_resumen", index=False)

pd.set_option("display.width", 220)
print(t[t.k == K_PRINCIPAL].round(4).to_string(index=False))
print(r.round(3).to_string(index=False))
