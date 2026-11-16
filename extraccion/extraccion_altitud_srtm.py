#!/usr/bin/env python3
"""Extrae la altitud media de los 343 municipios de Bolivia desde Earth Engine (SRTM, 30 m).

Para la Etapa 5 (robustez): control por región ecológica del coeficiente de NDVI
(opción C aprobada el 13/11/2026). La altitud separa el altiplano de los valles y llanos.

Usa las mismas funciones, límites municipales, manejo de geometrías y tareas por lotes que
extraccion_gee_2023.py. Debe estar en la MISMA carpeta que ese script y que
municipios_bolivia_2024_detalle_shp.zip y tabla_municipios_ine.csv.

Variables que produce (salidas/altitud_srtm.csv):
    elev_media_m     altitud media del municipio (m s. n. m.)
    elev_de_m        desviación estándar de la altitud dentro del municipio (m)
    pct_sobre_3000   % del área del municipio a 3000 m o más

Datos: NASA SRTM Digital Elevation 30 m, versión 3 (USGS/SRTMGL1_003), banda elevation.
Escala de cálculo: 30 m (nativa). Reductor zonal: media y desviación estándar.

Orden de uso:
    python extraccion_altitud_srtm.py conexion
    python extraccion_altitud_srtm.py completo --confirmar
    python extraccion_altitud_srtm.py estado --esperar
    python extraccion_altitud_srtm.py descargar
Luego sube salidas/altitud_srtm.csv a la carpeta "Datos" de la tesis en Google Drive.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

import extraccion_gee_2023 as base   # mismas funciones de la extracción de 2023

SRTM = "USGS/SRTMGL1_003"
BANDA = "elevation"
ESCALA_M = 30
UMBRAL_ALTO_M = 3000
PREFIJO = f"srtm_e{ESCALA_M:03d}_c"


def calculo_altitud(ee, fc):
    dem = ee.Image(SRTM).select(BANDA)
    img = dem.rename("elev").addBands(dem.gte(UMBRAL_ALTO_M).rename("alto"))
    reductor = ee.Reducer.mean().combine(ee.Reducer.stdDev(), sharedInputs=True)
    # Misma función de reducción de la extracción de 2023 (tileScale 4, bestEffort apagado).
    return base._reducir(ee, fc, img, reductor, "EPSG:4326", ESCALA_M)


def cmd_conexion(a):
    ee = base.iniciar(a.proyecto)
    info = ee.Image(SRTM).select(BANDA)
    escala = info.projection().nominalScale().getInfo()
    pto = ee.Geometry.Point([-68.15, -16.50])   # La Paz, para comprobar el orden de magnitud
    valor = info.reduceRegion(ee.Reducer.first(), pto, 30).get(BANDA).getInfo()
    print(f"Proyecto {a.proyecto} conectado | SRTM escala nativa: {escala:.1f} m | altitud en La Paz: {valor} m")
    if not (2500 <= (valor or 0) <= 4500):
        sys.exit("La altitud de prueba en La Paz no es plausible. No sigas sin revisar esto.")


def cmd_completo(a):
    g = base.cargar_limites(a.limites)
    planes = [(f"{PREFIJO}{i:02d}", p) for i, p in enumerate(base.dividir(g, max_km2=a.max_km2))]
    print(f"Tareas previstas: {len(planes)} | escala {ESCALA_M} m | tileScale {base.TILE_SCALE}")
    if not a.confirmar:
        sys.exit("No se envió nada. Añade --confirmar para consumir cuota.")
    ee = base.iniciar(a.proyecto)
    ruta = base.asegurar_carpeta(ee, a.proyecto)
    ya, act = base.existentes(ee, ruta), base.tareas_activas_y_costos(ee)
    conteo = {}
    for nombre, p in planes:
        r = base.enviar(ee, a.proyecto, nombre, calculo_altitud(ee, base.coleccion_de(ee, p)), ya, act)
        conteo[r] = conteo.get(r, 0) + 1
    print(conteo)
    registrar(ee, a, "completo", [n for n, _ in planes])


def cmd_estado(a):
    a.prefijo = PREFIJO
    base.cmd_estado(a)


def cmd_descargar(a):
    ee = base.iniciar(a.proyecto)
    g = base.cargar_limites(a.limites)
    ruta = base.carpeta(a.proyecto)
    partes = sorted(n for n in base.existentes(ee, ruta) if n.startswith(PREFIJO))
    if not partes:
        sys.exit("No hay resultados de altitud todavía. Revisa con: estado --esperar")
    d = pd.DataFrame([p for n in partes for p in base._leer(ee, f"{ruta}/{n}")])
    d = d.rename(columns={"elev_mean": "elev_media_m", "elev_stdDev": "elev_de_m"})
    d["pct_sobre_3000"] = d["alto_mean"] * 100
    d = d[["codigo_ine", "elev_media_m", "elev_de_m", "pct_sobre_3000"]]
    claves = g[["codigo_ine", "nombre_dep", "nombre_prov", "nombre_mun", "area_km2"]]
    salida = claves.merge(d, on="codigo_ine", how="left")
    qa = base.control_calidad("altitud_srtm", salida, ["elev_media_m", "elev_de_m", "pct_sobre_3000"],
                              {"elev_media_m": (50, 6500), "pct_sobre_3000": (0, 100)})
    base.SALIDAS.mkdir(exist_ok=True)
    salida.to_csv(base.SALIDAS / "altitud_srtm.csv", index=False, encoding="utf-8")
    (base.SALIDAS / "control_calidad_altitud.txt").write_text("\n".join(qa), encoding="utf-8")
    registrar(ee, a, "descargar", partes)
    print("\n".join(qa))
    print(f"\nGuardado: {base.SALIDAS / 'altitud_srtm.csv'}")


def registrar(ee, a, etapa, tareas):
    """Añade la extracción de altitud a salidas/procedencia.json (para el Capítulo III)."""
    ruta = base.SALIDAS / "procedencia.json"
    base.SALIDAS.mkdir(exist_ok=True)
    try:
        registro = json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        registro = []
    registro.append({"etapa": f"altitud_{etapa}", "fecha_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "proyecto": a.proyecto, "earthengine_api": getattr(ee, "__version__", "desconocida"),
                     "limites": Path(a.limites).name,
                     "altitud": {"coleccion": SRTM, "banda": BANDA, "escala_m": ESCALA_M, "crs": "EPSG:4326",
                                 "reductor_zonal": "mean + stdDev", "umbral_alto_m": UMBRAL_ALTO_M},
                     "reduceRegion": {"tileScale": base.TILE_SCALE, "bestEffort": False, "maxPixels": 1e13},
                     "tareas": tareas})
    ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["conexion", "completo", "estado", "descargar"])
    p.add_argument("--proyecto", default=base.PROYECTO)
    p.add_argument("--limites", default=base.LIMITES)
    p.add_argument("--max-km2", type=float, default=20_000, help="Área máxima por tarea (km²)")
    p.add_argument("--confirmar", action="store_true")
    p.add_argument("--esperar", action="store_true")
    p.add_argument("--tile-scale", type=int, help="Sube tileScale si Earth Engine se queda sin memoria")
    a = p.parse_args(argv)
    if a.tile_scale:
        base.TILE_SCALE = a.tile_scale
    globals()[f"cmd_{a.comando}"](a)


if __name__ == "__main__":
    main()
