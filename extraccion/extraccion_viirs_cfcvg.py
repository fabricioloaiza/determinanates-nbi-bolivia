# -*- coding: utf-8 -*-
"""Reextracción de VIIRS 2023 excluyendo los píxeles sin observaciones despejadas (cf_cvg = 0).

Motivo (revisión v4.5, punto 3f): en `extraccion_gee_2023.py`, `calculo_viirs` promedia `avg_rad` de la
colección mensual NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG sin enmascarar por `cf_cvg`. En ese producto, un
píxel sin observaciones despejadas en el mes tiene avg_rad = 0 (el catálogo pide usar cf_cvg y no suponer
que un cero significa ausencia de luz). Por eso esos píxeles entraron como cero en el promedio municipal
de cada mes y, por tanto, en `viirs_media_anual`.

Este script NO cambia la extracción original ni la variable del modelo principal. Exporta, por municipio:
    viirs_orig_m01..m12      media de avg_rad del mes sin máscara (debe reproducir viirs_m01..m12 originales)
    viirs_cf_m01..m12        media de avg_rad del mes solo en píxeles con cf_cvg > 0 (vacío si no hay ninguno)
    viirs_frac_valida_m01..  proporción de píxeles del municipio con cf_cvg > 0 en el mes
    viirs_cfcvg_m01..        media de cf_cvg del mes (número de observaciones despejadas)
    viirs_pix_media_valida   media anual por píxel sobre los meses con cf_cvg > 0, luego media zonal
    viirs_pix_media_pond_cf  media anual por píxel ponderada por cf_cvg, luego media zonal
Y en `descargar` calcula `viirs_media_anual_cf` = media de viirs_cf_m01..m12 ignorando los meses vacíos
(la misma construcción que `viirs_media_anual`, pero sin los ceros por falta de cobertura).

Usa la misma geometría, proyección y escala nativas que `calculo_viirs`, y las funciones de
`extraccion_gee_2023.py` (lotes, envío, lectura de assets).

Uso (desde la carpeta extraccion/):
    python extraccion_viirs_cfcvg.py completo --confirmar     # envía las tareas a Earth Engine
    python extraccion_viirs_cfcvg.py estado                   # muestra el estado de las tareas
    python extraccion_viirs_cfcvg.py descargar                # arma salidas/viirs_cfcvg_2023.csv
"""
import argparse
import sys

import pandas as pd

import extraccion_gee_2023 as base

PREFIJO = "viirs_cf_2023_c"


def calculo_viirs_cf(ee, fc):
    c = ee.ImageCollection(base.VIIRS).filterDate(base.INICIO, base.FIN).sort("system:time_start")
    proy = c.first().select("avg_rad").projection()

    def enmascarar(img):
        return img.select("avg_rad").updateMask(img.select("cf_cvg").gt(0))

    lista = c.toList(12)
    bandas = []
    for m in range(12):
        img = ee.Image(lista.get(m))
        cf = img.select("cf_cvg")
        bandas += [img.select("avg_rad").rename(f"viirs_orig_m{m + 1:02d}"),
                   enmascarar(img).rename(f"viirs_cf_m{m + 1:02d}"),
                   cf.gt(0).rename(f"viirs_frac_valida_m{m + 1:02d}"),
                   cf.rename(f"viirs_cfcvg_m{m + 1:02d}")]
    valida = c.map(enmascarar)
    rad_x_cf = c.map(lambda i: i.select("avg_rad").multiply(i.select("cf_cvg")))
    pond = rad_x_cf.sum().divide(c.select("cf_cvg").sum().selfMask())
    img = (ee.Image.cat(bandas)
           .addBands(valida.mean().rename("viirs_pix_media_valida"))
           .addBands(pond.rename("viirs_pix_media_pond_cf")))
    return base._reducir(ee, fc, img, ee.Reducer.mean(), proy, proy.nominalScale())


def cmd_completo(a):
    g = base.cargar_limites(a.limites)
    planes = [(f"{PREFIJO}{i:02d}", p) for i, p in enumerate(base.dividir(g))]
    print(f"Tareas previstas: {len(planes)} (mismos lotes que VIIRS en la extracción original)")
    if not a.confirmar:
        sys.exit("No se envió nada. Añade --confirmar para consumir cuota.")
    ee = base.iniciar(a.proyecto)
    n = ee.ImageCollection(base.VIIRS).filterDate(base.INICIO, base.FIN).size().getInfo()
    if n != 12:
        sys.exit(f"Se esperaban 12 imágenes mensuales de VIIRS en {base.ANIO} y hay {n}. No sigas sin revisar esto.")
    ruta = base.asegurar_carpeta(ee, a.proyecto)
    ya, act = base.existentes(ee, ruta), base.tareas_activas_y_costos(ee)
    conteo = {}
    for nombre, p in planes:
        r = base.enviar(ee, a.proyecto, nombre, calculo_viirs_cf(ee, base.coleccion_de(ee, p)), ya, act)
        conteo[r] = conteo.get(r, 0) + 1
    print(conteo)


def cmd_estado(a):
    ee = base.iniciar(a.proyecto)
    act = base.tareas_activas_y_costos(ee)
    for nombre, d in sorted(act.items()):
        if nombre.startswith(PREFIJO):
            print(nombre, d)


def cmd_descargar(a):
    ee = base.iniciar(a.proyecto)
    g = base.cargar_limites(a.limites)
    ruta = base.carpeta(a.proyecto)
    partes = sorted(n for n in base.existentes(ee, ruta) if n.startswith(PREFIJO))
    if not partes:
        sys.exit("No hay resultados. Revisa el estado de las tareas.")
    d = pd.DataFrame([p for n in partes for p in base._leer(ee, f"{ruta}/{n}")])
    meses = [f"viirs_cf_m{m:02d}" for m in range(1, 13)]
    for c in meses:
        if c not in d:
            d[c] = pd.NA
    d[meses] = d[meses].apply(pd.to_numeric, errors="coerce")
    d["viirs_media_anual_cf"] = d[meses].mean(axis=1, skipna=True)
    orig = [f"viirs_orig_m{m:02d}" for m in range(1, 13)]
    d[orig] = d[orig].apply(pd.to_numeric, errors="coerce")
    d["viirs_media_anual_orig"] = d[orig].mean(axis=1)
    d["viirs_meses_sin_cobertura"] = d[meses].isna().sum(axis=1)
    claves = g[["codigo_ine", "nombre_dep", "nombre_prov", "nombre_mun", "area_km2"]]
    salida = claves.merge(d.drop(columns=[c for c in ("system:index",) if c in d]), on="codigo_ine", how="left")
    cols = ["viirs_media_anual_orig", "viirs_media_anual_cf", "viirs_pix_media_valida", "viirs_pix_media_pond_cf"]
    qa = base.control_calidad("viirs_cfcvg_2023", salida, cols + ["viirs_meses_sin_cobertura"])
    base.SALIDAS.mkdir(exist_ok=True)
    salida.to_csv(base.SALIDAS / "viirs_cfcvg_2023.csv", index=False, encoding="utf-8")
    (base.SALIDAS / "control_calidad_viirs_cfcvg.txt").write_text("\n".join(qa), encoding="utf-8")
    print("\n".join(qa))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["completo", "estado", "descargar"])
    p.add_argument("--proyecto", default=base.PROYECTO)
    p.add_argument("--limites", default=base.LIMITES)
    p.add_argument("--confirmar", action="store_true")
    a = p.parse_args(argv)
    globals()[f"cmd_{a.comando}"](a)


if __name__ == "__main__":
    main()
