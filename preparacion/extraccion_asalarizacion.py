# -*- coding: utf-8 -*-
"""
extraccion_asalarizacion.py  -  Tasa de asalarización (ASAL) municipal, Censo 2024

Uso:
    python extraccion_asalarizacion.py <CARACTERÍSTICAS_ECONÓMICAS.xlsx> <municipios_simplificado.geojson>
                                       <base_analisis_343.csv> <carpeta_salida>

Fuente: INE, tabulados por municipio del Censo 2024, «Características económicas».
  - Cuadro 4: población ocupada de 14 o más años por categoría ocupacional (número). Nota (2) del INE:
    «Empleada(o) u obrera(o) incluye a los trabajadores del hogar».
  - Cuadro 1: condición de actividad (para validar la unión recalculando la Tasa de Ocupación).
Se usa la fila total de cada municipio (ambos sexos, área total, todas las edades) del bloque 2024.

Definición (tesis, apartado 3.4.3.6, ecuación 15):
    ASAL_i = Empleada(o) u obrera(o)_i / (Total ocupados_i − Sin especificar_i) × 100

Unión con los 343 códigos INE: por departamento, provincia y nombre del municipio/TIOC (nombres del
geojson de límites, que trae codigo_ine). Validación de la unión: la TO recalculada con el Cuadro 1 debe
coincidir con la TO de base_analisis_343.csv.

Salidas: asalarizacion_censo2024.csv y reporte_asalarizacion.txt.
"""
import argparse
import json
import re
import unicodedata

import numpy as np
import openpyxl
import pandas as pd
from scipy import stats

ap = argparse.ArgumentParser()
ap.add_argument("xlsx"); ap.add_argument("geojson"); ap.add_argument("base"); ap.add_argument("salida")
a = ap.parse_args()
out = a.salida.rstrip("/")
reporte = []


def log(*x):
    s = " ".join(str(v) for v in x)
    print(s)
    reporte.append(s)


def norm(s):
    s = unicodedata.normalize("NFC", str(s)).replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s).strip().casefold()
    return s.replace("tioca", "tioc-").replace("tioc - ", "tioc-")


wb = openpyxl.load_workbook(a.xlsx, read_only=True)


def bloque_2024(filas):
    """Índice de la primera columna del bloque 2024 (fila de años del encabezado)."""
    for r in filas[:8]:
        if 2024 in r:
            return list(r).index(2024)
    raise ValueError("No se encontró el bloque 2024")


def totales_municipales(filas):
    """Fila total de cada municipio: NIVEL = Municipio/TIOC y columna de área/edad igual al nombre."""
    t = [r for r in filas if r[2] == "Municipio/TIOC" and r[6] == r[5]]
    assert len(t) == 343, f"Se esperaban 343 filas totales municipales y hay {len(t)}"
    return t


# ------------------------------------------------------------------ Cuadro 4
f4 = list(wb["4"].iter_rows(values_only=True))
log("Cuadro 4:", " ".join(str(f4[2][1]).split()))
i0 = bloque_2024(f4)
etq = {}
j = i0
while j < len(f4[5]) and (j == i0 or f4[4][j] is None):
    if f4[5][j] is not None:
        etq[j] = " ".join(str(f4[5][j]).split())
    j += 1
log("Categorías 2024 (columna del total):", etq)
assert all(f4[6][c] == "Total" for c in etq), "La primera subcolumna de cada categoría no es el total"
CAT = {"total": "Total (1)", "cuenta_propia": "Trabajadora(or) por cuenta propia",
       "asalariados": "Empleada(o) u obrera(o) (2)", "empleador": "Empleadora(or) o socia(o)",
       "familiar_sin_rem": "Trabajadora(or) familiar o aprendiz sin remuneración (3)",
       "cooperativista": "Cooperativista de producción", "sin_especificar": "Sin especificar"}
col4 = {k: next(c for c, e in etq.items() if e == v) for k, v in CAT.items()}
assert len(set(col4.values())) == len(CAT) == len(etq), "Las categorías no coinciden con las esperadas"
nota = [r for r in f4 if r[1] and "trabajadores del hogar" in str(r[1])]
log("Nota (2) del INE:", "presente" if nota else "NO ENCONTRADA",
    "- «Empleada(o) u obrera(o) incluye a los trabajadores del hogar»" if nota else "")

c4 = pd.DataFrame([{"dep": r[3], "prov": r[4], "mun": r[5], **{k: r[c] for k, c in col4.items()}}
                   for r in totales_municipales(f4)])
pais4 = next(r for r in f4 if r[2] == "País" and r[6] == "Bolivia")

# ------------------------------------------------------------------ Cuadro 1 (validación)
f1 = list(wb["1"].iter_rows(values_only=True))
i1 = bloque_2024(f1)
# Bloque 2024: PT, PENT (total, H, M), PEA total, PO (H, M), PD (H, M), PEI (total, H, M), sin especificar
assert "PEA" in str(f1[6][i1 + 4]) and "PEI" in str(f1[6][i1 + 9]) and "(PO)" in str(f1[7][i1 + 5]), \
    "La estructura del Cuadro 1 no es la esperada"
c1 = pd.DataFrame([{"dep": r[3], "prov": r[4], "mun": r[5], "pea": r[i1 + 4],
                    "ocupados_c1": r[i1 + 5] + r[i1 + 6], "pei": r[i1 + 9]} for r in totales_municipales(f1)])
c1["to_c1"] = c1.ocupados_c1 / (c1.pea + c1.pei) * 100

# ------------------------------------------------------------------ unión con codigo_ine
gj = json.load(open(a.geojson, encoding="utf-8"))
cw = pd.DataFrame([f["properties"] for f in gj["features"]])
assert len(cw) == 343 and cw.codigo_ine.is_unique
cw["clave"] = [f"{norm(x)}|{norm(y)}|{norm(z)}" for x, y, z in zip(cw.nombre_dep, cw.nombre_prov, cw.nombre_mun)]
for d in (c4, c1):
    d["clave"] = [f"{norm(x)}|{norm(y)}|{norm(z)}" for x, y, z in zip(d.dep, d.prov, d.mun)]
for nombre, d in (("Cuadro 4", c4), ("Cuadro 1", c1), ("límites", cw)):
    assert d.clave.is_unique, f"Claves duplicadas en {nombre}"
sin_par = sorted(set(c4.clave) ^ set(cw.clave))
if sin_par:
    log("Municipios sin pareja:", sin_par)
    raise SystemExit("Unión incompleta: revisar nombres antes de seguir")
df = cw[["codigo_ine", "nombre_dep", "nombre_prov", "nombre_mun", "clave"]].merge(
    c4.drop(columns=["dep", "prov", "mun"]), on="clave", validate="one_to_one").merge(
    c1[["clave", "ocupados_c1", "pea", "pei", "to_c1"]], on="clave", validate="one_to_one")
assert len(df) == 343
log("Unión: 343 de 343 municipios por departamento, provincia y nombre.")

# ------------------------------------------------------------------ cálculo
cats = ["cuenta_propia", "asalariados", "empleador", "familiar_sin_rem", "cooperativista"]
df["ocupados_c4"] = df.pop("total")
df["ocupados_con_categoria"] = df.ocupados_c4 - df.sin_especificar
df["asal_pct"] = df.asalariados / df.ocupados_con_categoria * 100
for c in cats:
    df[f"pct_{c}"] = df[c] / df.ocupados_con_categoria * 100
df["pct_sin_especificar"] = df.sin_especificar / df.ocupados_c4 * 100

# ------------------------------------------------------------------ validaciones
base = pd.read_csv(a.base, dtype={"codigo_ine": str})
v = df.merge(base[["codigo_ine", "NBI", "TO"]], on="codigo_ine", how="left", validate="one_to_one")
log("\n4.a  Filas:", len(df), "| códigos únicos:", df.codigo_ine.is_unique, "| nulos:", int(df.isna().sum().sum()),
    "| ASAL en [0, 100]:", bool(df.asal_pct.between(0, 100).all()))
dif_suma = df[cats + ["sin_especificar"]].sum(axis=1) - df.ocupados_c4
log("4.b  Suma de categorías = total del Cuadro 4 en", int((dif_suma == 0).sum()), "de 343;",
    "máxima diferencia absoluta:", int(dif_suma.abs().max()))
dif_oc = df.ocupados_c4 - df.ocupados_c1
log("4.c  Ocupados Cuadro 4 = ocupados Cuadro 1 en", int((dif_oc == 0).sum()), "de 343;",
    "máxima diferencia absoluta:", int(dif_oc.abs().max()))
dif_to = (v.to_c1 - v.TO).abs()
log("4.d  TO recalculada (Cuadro 1) frente a la TO de la base: diferencia absoluta máxima", f"{dif_to.max():.2e}",
    "->", "UNIÓN CORRECTA" if dif_to.max() <= 0.01 else "UNIÓN CON ERRORES")
if dif_to.max() > 0.01:
    log(v.loc[dif_to > 0.01, ["codigo_ine", "nombre_mun", "to_c1", "TO"]].to_string())
    raise SystemExit("La TO no coincide: no se guarda nada")
c = {k: pais4[col] for k, col in col4.items()}
asal_nac = c["asalariados"] / (c["total"] - c["sin_especificar"]) * 100
asal_suma = df.asalariados.sum() / df.ocupados_con_categoria.sum() * 100
log(f"4.e  ASAL nacional (fila Bolivia del Cuadro 4): {asal_nac:.3f} %; con la suma de los 343 municipios: "
    f"{asal_suma:.3f} %; ocupados Bolivia {c['total']:,} frente a suma municipal {int(df.ocupados_c4.sum()):,}")
d = df.asal_pct.describe()
log(f"4.f  ASAL: media {d['mean']:.2f}; desv. {d['std']:.2f}; mín. {d['min']:.2f}; mediana {d['50%']:.2f}; "
    f"máx. {d['max']:.2f}")
orden = df.sort_values("asal_pct")[["codigo_ine", "nombre_dep", "nombre_mun", "asal_pct"]]
log("     5 más bajos:\n" + orden.head(5).to_string(index=False))
log("     5 más altos:\n" + orden.tail(5).to_string(index=False))
for var in ("NBI", "TO"):
    log(f"     ASAL con {var}: Pearson {v.asal_pct.corr(v[var]):+.3f}; "
        f"Spearman {stats.spearmanr(v.asal_pct, v[var])[0]:+.3f}")
log("     TO con las categorías (Pearson / Spearman):")
for cc in ["pct_" + x for x in cats]:
    log(f"       {cc:22s} {v.TO.corr(v[cc]):+.3f} / {stats.spearmanr(v.TO, v[cc])[0]:+.3f}")
log("     % sin especificar sobre ocupados: media", f"{df.pct_sin_especificar.mean():.2f};",
    "máx.", f"{df.pct_sin_especificar.max():.2f}")

cols = (["codigo_ine", "nombre_dep", "nombre_prov", "nombre_mun", "ocupados_c4", "ocupados_c1",
         "asalariados", "sin_especificar", "ocupados_con_categoria", "asal_pct"] +
        [x for x in cats if x != "asalariados"] + ["pct_" + x for x in cats if x != "asalariados"] +
        ["pct_sin_especificar"])
df[cols].to_csv(f"{out}/asalarizacion_censo2024.csv", index=False, encoding="utf-8")
open(f"{out}/reporte_asalarizacion.txt", "w", encoding="utf-8").write("\n".join(reporte) + "\n")
print("\nGuardado:", f"{out}/asalarizacion_censo2024.csv")
