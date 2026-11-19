# -*- coding: utf-8 -*-
"""
comparar_salidas.py  -  Compara dos corridas completas del modelo (correr_todo.sh), celda por celda y píxel a píxel

Uso:
    python pruebas/comparar_salidas.py <carpeta_A> <carpeta_B> <carpeta_informe>

Para cada xlsx presente en A y en B, y cada hoja, compara por posición:
  - celdas numéricas: cambian si difieren al redondeo de la tesis (3 decimales en columnas de valores p o q,
    2 decimales en el resto: coeficientes, z, AIC, pseudo-R², λ, I de Moran, VIF, porcentajes);
  - celdas de texto: cualquier diferencia (decisiones, categorías, nombres de municipios en listas ordenadas);
  - cambios de forma (filas o columnas) y de encabezados.
Para cada png, compara píxel a píxel e informa el % de píxeles distintos.

Salidas: comparacion_salidas.xlsx (resumen por hoja, celdas que cambian, figuras) e informe_comparacion.md.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

dir_a, dir_b, dir_out = (Path(x) for x in sys.argv[1:4])
dir_out.mkdir(parents=True, exist_ok=True)
P_COL = re.compile(r"(^|[\s(])[pq]($|[\s(_.])", re.IGNORECASE)


def decimales(col):
    return 3 if P_COL.search(str(col)) or str(col).lower().startswith(("p ", "p(", "q ")) else 2


def etapa(nombre):
    m = re.match(r"etapa(\d+)", nombre)
    return int(m.group(1)) if m else {"cifras_complementarias.xlsx": 8, "supuestos_distribucion.xlsx": 9}.get(nombre, -1)


resumen, celdas, figuras = [], [], []
for fa in sorted(dir_a.glob("*.xlsx")):
    fb = dir_b / fa.name
    if not fb.exists():
        resumen.append({"Archivo": fa.name, "Hoja": "—", "Nota": "falta en B"})
        continue
    ha, hb = pd.read_excel(fa, sheet_name=None, header=0), pd.read_excel(fb, sheet_name=None, header=0)
    for hoja in sorted(set(ha) | set(hb), key=lambda h: list(ha).index(h) if h in ha else 999):
        if hoja not in ha or hoja not in hb:
            resumen.append({"Archivo": fa.name, "Etapa": etapa(fa.name), "Hoja": hoja,
                            "Nota": "hoja solo en " + ("A" if hoja in ha else "B")})
            continue
        a, b = ha[hoja], hb[hoja]
        nota = []
        if list(a.columns) != list(b.columns):
            nota.append("encabezados distintos")
        if a.shape != b.shape:
            nota.append(f"forma {a.shape} → {b.shape}")
        nr, nc = min(len(a), len(b)), min(a.shape[1], b.shape[1])
        n_num = n_txt = 0
        max_dif = 0.0
        for j in range(nc):
            col = b.columns[j]
            d = decimales(col)
            for i in range(nr):
                va, vb = a.iat[i, j], b.iat[i, j]
                if pd.isna(va) and pd.isna(vb):
                    continue
                num_a = isinstance(va, (int, float, np.number)) and not isinstance(va, bool)
                num_b = isinstance(vb, (int, float, np.number)) and not isinstance(vb, bool)
                if num_a and num_b and not (pd.isna(va) or pd.isna(vb)):
                    dif = abs(float(vb) - float(va))
                    max_dif = max(max_dif, dif)
                    if round(float(va), d) != round(float(vb), d):
                        n_num += 1
                        celdas.append({"Etapa": etapa(fa.name), "Archivo": fa.name, "Hoja": hoja, "Fila": i + 2,
                                       "Columna": col, "Rótulo de la fila": str(b.iat[i, 0]), "Tipo": "número",
                                       "Decimales": d, "A": va, "B": vb, "B − A": float(vb) - float(va)})
                elif str(va) != str(vb):
                    n_txt += 1
                    celdas.append({"Etapa": etapa(fa.name), "Archivo": fa.name, "Hoja": hoja, "Fila": i + 2,
                                   "Columna": col, "Rótulo de la fila": str(b.iat[i, 0]), "Tipo": "texto",
                                   "Decimales": None, "A": va, "B": vb, "B − A": None})
        resumen.append({"Archivo": fa.name, "Etapa": etapa(fa.name), "Hoja": hoja, "Filas": len(b),
                        "Columnas": b.shape[1], "Celdas numéricas que cambian al redondeo": n_num,
                        "Celdas de texto que cambian": n_txt, "Máx. |B − A| sin redondear": max_dif,
                        "Nota": "; ".join(nota)})
for fb in sorted(dir_b.glob("*.xlsx")):
    if not (dir_a / fb.name).exists():
        resumen.append({"Archivo": fb.name, "Hoja": "—", "Nota": "solo en B"})

for pa in sorted(dir_a.glob("*.png")):
    pb = dir_b / pa.name
    if not pb.exists():
        figuras.append({"Figura": pa.name, "Cambia": "falta en B"})
        continue
    ia, ib = np.asarray(Image.open(pa).convert("RGB")), np.asarray(Image.open(pb).convert("RGB"))
    if ia.shape != ib.shape:
        figuras.append({"Figura": pa.name, "Cambia": "sí", "% píxeles distintos": np.nan,
                        "Nota": f"tamaño {ia.shape[:2]} → {ib.shape[:2]}"})
        continue
    dist = (ia != ib).any(axis=2).mean() * 100
    figuras.append({"Figura": pa.name, "Cambia": "sí" if dist > 0 else "no", "% píxeles distintos": dist, "Nota": ""})

tr, tc, tf = pd.DataFrame(resumen), pd.DataFrame(celdas), pd.DataFrame(figuras)
with pd.ExcelWriter(dir_out / "comparacion_salidas.xlsx", engine="openpyxl") as xw:
    tr.to_excel(xw, sheet_name="Resumen_por_hoja", index=False)
    (tc if len(tc) else pd.DataFrame({"Nota": ["ninguna celda cambia"]})).to_excel(xw, sheet_name="Celdas_que_cambian",
                                                                               index=False)
    tf.to_excel(xw, sheet_name="Figuras", index=False)

lin = [f"# Comparación de salidas: {dir_a.name} (A) frente a {dir_b.name} (B)", "",
       "Redondeo usado: 3 decimales en columnas de valores p o q; 2 decimales en el resto.", "",
       "## Hojas con cambios", "", "| Archivo | Hoja | Números que cambian | Textos que cambian | Nota |", "|---|---|---|---|---|"]
for _, r in tr.iterrows():
    n1, n2 = r.get("Celdas numéricas que cambian al redondeo", 0), r.get("Celdas de texto que cambian", 0)
    if (pd.notna(n1) and n1) or (pd.notna(n2) and n2) or (isinstance(r.get("Nota"), str) and r.get("Nota")):
        lin.append(f"| {r['Archivo']} | {r['Hoja']} | {0 if pd.isna(n1) else int(n1)} | {0 if pd.isna(n2) else int(n2)} | {r.get('Nota') or ''} |")
sin = tr[(tr.get("Celdas numéricas que cambian al redondeo", 0).fillna(0) == 0)
         & (tr.get("Celdas de texto que cambian", 0).fillna(0) == 0) & (tr.Nota.fillna("") == "")]
lin += ["", f"Hojas sin cambios: {len(sin)} de {len(tr)}.", "", "## Figuras", "",
        f"Cambian {int((tf.Cambia == 'sí').sum())} de {len(tf)}:", ""]
lin += [f"- {r.Figura} ({r['% píxeles distintos']:.3f} % de píxeles)" for _, r in tf[tf.Cambia == "sí"].iterrows()]
lin += ["", "No cambian: " + ", ".join(tf[tf.Cambia == "no"].Figura)]
(dir_out / "informe_comparacion.md").write_text("\n".join(lin) + "\n", encoding="utf-8")
print("\n".join(lin))
print(f"\nCeldas que cambian: {len(tc)} (detalle en comparacion_salidas.xlsx)")
