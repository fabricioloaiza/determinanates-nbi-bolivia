#!/usr/bin/env python3
"""Extrae VIIRS, Sentinel-2 (NDVI y MNDWI) y MODIS 2023 para los 343 municipios de Bolivia.

Método adaptado de Peñafiel (2026). Las diferencias y supuestos están en METODO, abajo.
Calcula en Earth Engine con tareas por lotes, guarda los resultados como tablas en tu
proyecto y luego las descarga a salidas/. No usa Google Drive ni Cloud Storage.

Instalación:
    pip install earthengine-api geopandas
    earthengine authenticate

Orden de uso:
    python extraccion_gee_2023.py validar
    python extraccion_gee_2023.py conexion
    python extraccion_gee_2023.py piloto
    python extraccion_gee_2023.py estado --esperar
    python extraccion_gee_2023.py reporte
    # Revisa el reporte y decide la escala de Sentinel-2. Recién entonces:
    python extraccion_gee_2023.py completo --escala-s2 N --confirmar
    python extraccion_gee_2023.py estado --esperar
    python extraccion_gee_2023.py descargar --escala-s2 N
"""
import argparse
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd

PROYECTO = "panchogeta777"
BASE = Path(__file__).resolve().parent
LIMITES = BASE / "municipios_bolivia_2024_detalle_shp.zip"
TABLA_INE = BASE / "tabla_municipios_ine.csv"
SALIDAS = BASE / "salidas"
CARPETA_GEE = "tesis_nbi_2023"
ANIO = 2023
INICIO, FIN = f"{ANIO}-01-01", f"{ANIO + 1}-01-01"  # El límite final está excluido.

VIIRS = "NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG"
VIIRS_ANUAL = "NOAA/VIIRS/DNB/ANNUAL_V22"  # Anual VNL V2.2; average_masked filtra incendios y fondo.
S2 = "COPERNICUS/S2_HARMONIZED"
MODIS = "MODIS/061/MCD12Q1"
CLASE_URBANA = 13       # LC_Type1 (IGBP): tierras urbanas y construidas.
# Cobertura construida a 10 m (reemplaza a MODIS, aprobado el 11/11/2026).
WORLDCOVER = "ESA/WorldCover/v200"      # Año 2021; banda Map.
CLASE_WC = 50                           # Built-up.
DYNAMIC_WORLD = "GOOGLE/DYNAMICWORLD/V1"
CLASE_DW = 6                            # built en la banda label.
ESCALA_CONSTRUIDO = 10
MAX_NUBES = 20          # Filtro de escena de Peñafiel.
CS_PLUS = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
CS_BANDA = "cs_cdf"
CS_UMBRAL = 0.60        # Píxel despejado si cs_cdf >= 0,60 (el catálogo sugiere 0,50-0,65).
TILE_SCALE = 4          # Reparte el cálculo; no cambia la escala ni el resultado esperado.
MAX_BYTES = 3_500_000   # Geometría por lote; la solicitud final pesa ~1,9 veces más y el tope es 10 MB.
MAX_KM2_S2 = 5_000      # Tamaño máximo de un grupo de Sentinel-2, salvo un municipio mayor.
CUOTA_EECU_H = 150

# Pequeño, urbano y grande de Beni. El grande solo se prueba a 100 m para cuidar la cuota.
PILOTO = {"031404": "Tacachi", "030101": "Cochabamba", "080801": "Magdalena"}
PILOTO_S2 = [("031404", 10), ("030101", 10), ("031404", 100), ("030101", 100), ("080801", 100)]

METODO = """
- Sentinel-2: colección armonizada TOA y escenas con menos de 20 % de nubes, como Peñafiel.
  Cambio deliberado: antes de promediar se quitan los píxeles nublados con Cloud Score+
  (cs_cdf >= 0,60). Luego media anual de NDVI (B8, B4) y MNDWI (B3, B11) y media zonal.
  Se reportan escenas usadas y observaciones despejadas promedio por píxel. También incluye
  el 31 de diciembre, que el filtro de Peñafiel dejaba fuera.
- VIIRS: Peñafiel no publicó ese cuaderno y su definición exacta no se puede comprobar en el
  código. Se exporta el máximo anual por píxel y su media zonal (viirs_avg_rad_max) junto con
  dos alternativas calculadas con las 12 medias mensuales. Además se exporta el promedio anual
  enmascarado de VNL V2.2 (viirs_anual_masked), que descarta incendios y luz de fondo.
- MODIS: MCD12Q1 colección 061, clase urbana 13; auo = área urbana / área válida del píxel.
- Cobertura construida a 10 m (reemplaza a MODIS): principal ESA WorldCover v200 (2021,
  clase 50); robustez Dynamic World V1 2023 (moda anual de label por píxel, clase 6).
  % construido = área construida / área clasificada del municipio.
- La escala de Sentinel-2 no tiene valor por omisión: se decide después del piloto.
"""


# --- Datos locales ---------------------------------------------------------------------

def cargar_limites(ruta=LIMITES):
    """Lee la capa, normaliza columnas y falla si no hay exactamente 343 códigos únicos."""
    g = gpd.read_file(ruta).to_crs(4326)
    g = g.rename(columns={"nombre_pro": "nombre_prov", "superficie": "superficie_km2"})
    g["codigo_ine"] = g["codigo_ine"].astype(str).str.zfill(6)
    if len(g) != 343 or g["codigo_ine"].nunique() != 343:
        sys.exit(f"Se esperaban 343 códigos únicos; hay {g['codigo_ine'].nunique()} en {len(g)} filas.")
    if not g.is_valid.all():
        sys.exit(f"Hay {(~g.is_valid).sum()} geometrías inválidas.")
    g["area_km2"] = g.to_crs(6933).area / 1e6  # Proyección de áreas iguales.
    return g.sort_values("codigo_ine").reset_index(drop=True)


def _redondear(c):
    return [_redondear(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 6), round(c[1], 6)]


def geojson_de(geom):
    """Redondea a 6 decimales para aligerar la solicitud, salvo que eso vuelva inválido el polígono.

    En 5 municipios el redondeo crea autointersecciones; en Coripata (021402) eso hace que
    Earth Engine devuelva "Internal error". En esos casos se envía la geometría original.
    """
    from shapely.geometry import shape
    d = geom.__geo_interface__
    redondeada = {"type": d["type"], "coordinates": _redondear(d["coordinates"])}
    if shape(redondeada).is_valid:
        return redondeada
    return {"type": d["type"], "coordinates": json.loads(json.dumps(d["coordinates"]))}


def dividir(g, max_bytes=MAX_BYTES, max_km2=None):
    """Agrupa municipios para respetar el tamaño de consulta y, si aplica, el área máxima."""
    grupos, actual, bytes_, km2 = [], [], 0, 0.0
    for i, fila in g.iterrows():
        b = len(json.dumps(geojson_de(fila.geometry)))
        excede = bytes_ + b > max_bytes or (max_km2 is not None and km2 + fila.area_km2 > max_km2)
        if actual and excede:
            grupos.append(g.loc[actual])
            actual, bytes_, km2 = [], 0, 0.0
        actual.append(i)
        bytes_ += b
        km2 += fila.area_km2
    if actual:
        grupos.append(g.loc[actual])
    return grupos


# --- Earth Engine ----------------------------------------------------------------------

def iniciar(proyecto):
    import ee
    ee.Initialize(project=proyecto)
    return ee


def carpeta(proyecto):
    return f"projects/{proyecto}/assets/{CARPETA_GEE}"


def asegurar_carpeta(ee, proyecto):
    ruta = carpeta(proyecto)
    try:
        ee.data.getAsset(ruta)
    except ee.EEException:
        ee.data.createFolder(ruta)
    return ruta


def coleccion_de(ee, g):
    feats = [
        ee.Feature(ee.Geometry(geojson_de(f.geometry), None, False), {"codigo_ine": f.codigo_ine})
        for f in g.itertuples()
    ]
    return ee.FeatureCollection(feats)


def _reducir(ee, fc, img, reductor, crs, escala, extra=None):
    """Aplica reduceRegion por municipio; bestEffort queda apagado para no cambiar la escala."""
    def por_municipio(f):
        geom = f.geometry()
        valores = img.reduceRegion(
            reducer=reductor, geometry=geom, crs=crs, scale=escala,
            maxPixels=1e13, tileScale=TILE_SCALE, bestEffort=False,
        )
        salida = ee.Feature(geom.centroid(1000)).set(valores).set("codigo_ine", f.get("codigo_ine"))
        for nombre, coleccion in (extra or {}).items():
            salida = salida.set(nombre, coleccion.filterBounds(geom).size())
        return salida
    return fc.map(por_municipio)


def calculo_viirs(ee, fc):
    c = ee.ImageCollection(VIIRS).filterDate(INICIO, FIN)
    rad = c.select("avg_rad")
    proy = rad.first().projection()
    meses = [f"viirs_m{m:02d}" for m in range(1, 13)]
    img = (rad.max().rename("viirs_avg_rad_max")
           .addBands(rad.toBands().rename(meses))
           .addBands(c.select("cf_cvg").sum().rename("viirs_cf_cvg_suma"))
           .addBands(ee.ImageCollection(VIIRS_ANUAL).filterDate(INICIO, FIN).first()
                     .select("average_masked").rename("viirs_anual_masked")))
    return _reducir(ee, fc, img, ee.Reducer.mean(), proy, proy.nominalScale())


def calculo_modis(ee, fc):
    lc = ee.ImageCollection(MODIS).filterDate(INICIO, FIN).first().select("LC_Type1")
    proy = lc.projection()
    area = ee.Image.pixelArea()
    img = (lc.eq(CLASE_URBANA).multiply(area).rename("modis_urbano_m2")
           .addBands(area.updateMask(lc.mask()).rename("modis_valido_m2")))
    return _reducir(ee, fc, img, ee.Reducer.sum(), proy, proy.nominalScale())


def calculo_construido(ee, fc, bounds):
    """Área construida y área clasificada (m²) según WorldCover 2021 y Dynamic World 2023."""
    rect = ee.Geometry.Rectangle([float(x) for x in bounds], None, False)
    area = ee.Image.pixelArea()
    wc = ee.ImageCollection(WORLDCOVER).first().select("Map")
    dw = ee.ImageCollection(DYNAMIC_WORLD).filterDate(INICIO, FIN).filterBounds(rect).select("label")
    dw_moda = dw.reduce(ee.Reducer.mode())
    img = (wc.eq(CLASE_WC).multiply(area).rename("wc_construido_m2")
           .addBands(area.updateMask(wc.mask()).rename("wc_valido_m2"))
           .addBands(dw_moda.eq(CLASE_DW).multiply(area).rename("dw_construido_m2"))
           .addBands(area.updateMask(dw_moda.mask()).rename("dw_valido_m2"))
           .addBands(dw.count().multiply(area).rename("dw_obs_m2")))
    return _reducir(ee, fc, img, ee.Reducer.sum(), "EPSG:4326", ESCALA_CONSTRUIDO)


def calculo_s2(ee, fc, escala, bounds):
    rect = ee.Geometry.Rectangle([float(x) for x in bounds], None, False)
    escenas = (ee.ImageCollection(S2).filterDate(INICIO, FIN)
               .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_NUBES)).filterBounds(rect))
    # Se descartan las escenas sin Cloud Score+ en vez de usarlas sin máscara.
    c = (escenas.linkCollection(ee.ImageCollection(CS_PLUS), [CS_BANDA])
         .filter(ee.Filter.listContains("system:band_names", CS_BANDA)))

    def indices(i):
        despejado = i.select(CS_BANDA).gte(CS_UMBRAL)
        return (i.normalizedDifference(["B8", "B4"]).rename("ndvi")
                .addBands(i.normalizedDifference(["B3", "B11"]).rename("mndwi"))
                .updateMask(despejado))

    idx = c.map(indices)
    img = idx.mean().addBands(idx.select("ndvi").count().rename("obs_validas"))
    return _reducir(ee, fc, img, ee.Reducer.mean(), "EPSG:4326", escala,
                    extra={"n_escenas": escenas, "n_imagenes": c})


def tareas_activas_y_costos(ee):
    """Devuelve el último registro de cada tarea, según su nombre."""
    registros = {}
    for op in ee.data.listOperations():
        m = op.get("metadata", {})
        nombre = m.get("description")
        if nombre and nombre not in registros:
            registros[nombre] = {
                "estado": m.get("state"),
                "eecu_s": float(m.get("batchEecuUsageSeconds", 0) or 0),
                "error": (op.get("error") or {}).get("message", ""),
            }
    return registros


def existentes(ee, ruta):
    return {a["name"].split("/")[-1] for a in ee.data.listAssets({"parent": ruta}).get("assets", [])}


def enviar(ee, proyecto, nombre, fc, ya, activas):
    """Lanza la tarea salvo que el resultado exista o ya esté en curso; permite reanudar."""
    if nombre in ya:
        return "ya existe"
    if activas.get(nombre, {}).get("estado") in {"PENDING", "RUNNING"}:
        return "en curso"
    tarea = ee.batch.Export.table.toAsset(
        collection=fc, description=nombre, assetId=f"{carpeta(proyecto)}/{nombre}"
    )
    tarea.start()
    return "enviada"


# --- Comandos --------------------------------------------------------------------------

def cmd_validar(a):
    print(METODO)
    g = cargar_limites(a.limites)
    ine = pd.read_csv(TABLA_INE, dtype=str)
    faltan = set(g.codigo_ine) ^ set(ine.codigo_ine)
    print(f"Municipios: {len(g)} | Superficie: {g.area_km2.sum():,.0f} km² | Diferencias con el INE: {len(faltan)}")
    print(f"Grupos VIIRS y MODIS: {len(dividir(g))} | Grupos Sentinel-2: {len(dividir(g, max_km2=MAX_KM2_S2))}")
    print(f"Píxeles a 10 m en todo el país: {g.area_km2.sum() * 1e4:,.0f} por imagen")
    print(f"Municipios sobre 1e8 píxeles a 10 m: {(g.area_km2 > 1e4).sum()}")
    if faltan:
        sys.exit("La capa y la tabla del INE no coinciden.")


def cmd_conexion(a):
    ee = iniciar(a.proyecto)
    n_viirs = ee.ImageCollection(VIIRS).filterDate(INICIO, FIN).size().getInfo()
    n_anual = ee.ImageCollection(VIIRS_ANUAL).filterDate(INICIO, FIN).size().getInfo()
    print(f"VIIRS anual V2.2 2023: {n_anual} imagen")
    if n_anual != 1:
        sys.exit("Se esperaba 1 imagen anual de VIIRS V2.2 para 2023. No sigas sin revisar esto.")
    n_modis = ee.ImageCollection(MODIS).filterDate(INICIO, FIN).size().getInfo()
    print(f"Proyecto {a.proyecto} conectado | VIIRS 2023: {n_viirs} imágenes | MODIS 2023: {n_modis}")
    if n_viirs != 12 or n_modis != 1:
        sys.exit("Se esperaban 12 imágenes de VIIRS y 1 de MODIS. No sigas sin revisar esto.")
    # Prueba de Cloud Score+ en un punto de Cochabamba: todas las escenas deberían enlazarse.
    pto = ee.Geometry.Point([-66.16, -17.39])
    escenas = (ee.ImageCollection(S2).filterDate(INICIO, FIN).filterBounds(pto)
               .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", MAX_NUBES)))
    enlazadas = (escenas.linkCollection(ee.ImageCollection(CS_PLUS), [CS_BANDA])
                 .filter(ee.Filter.listContains("system:band_names", CS_BANDA)))
    n_e, n_l = escenas.size().getInfo(), enlazadas.size().getInfo()
    print(f"Sentinel-2 2023 en Cochabamba: {n_e} escenas | con Cloud Score+: {n_l}")
    if n_e == 0 or n_l < n_e:
        sys.exit("Cloud Score+ no cubre todas las escenas de prueba. No sigas sin revisar esto.")
    n_wc = ee.ImageCollection(WORLDCOVER).size().getInfo()
    n_dw = ee.ImageCollection(DYNAMIC_WORLD).filterDate(INICIO, FIN).filterBounds(pto).size().getInfo()
    print(f"WorldCover v200: {n_wc} imagen | Dynamic World 2023 en Cochabamba: {n_dw} imágenes")
    if n_wc != 1 or n_dw == 0:
        sys.exit("Falta WorldCover o Dynamic World 2023. No sigas sin revisar esto.")


def guardar_procedencia(ee, a, etapa, tareas=None):
    """Guarda en salidas/procedencia.json los parámetros de cada etapa para el Capítulo III."""
    SALIDAS.mkdir(exist_ok=True)
    ruta = SALIDAS / "procedencia.json"
    try:
        registro = json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        registro = []
    registro.append({
        "etapa": etapa,
        "fecha_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "proyecto": a.proyecto,
        "earthengine_api": getattr(ee, "__version__", "desconocida"),
        "periodo": [INICIO, FIN, "fin excluido"],
        "limites": Path(a.limites).name,
        "viirs": {"coleccion": VIIRS, "banda": "avg_rad", "reductor_zonal": "mean", "escala": "nativa",
                  "anual": {"coleccion": VIIRS_ANUAL, "banda": "average_masked"}},
        "modis": {"coleccion": MODIS, "banda": "LC_Type1", "clase_urbana": CLASE_URBANA,
                  "reductor_zonal": "sum", "escala": "nativa"},
        "construido": {"principal": {"coleccion": WORLDCOVER, "banda": "Map", "clase": CLASE_WC, "anio": 2021},
                       "robustez": {"coleccion": DYNAMIC_WORLD, "banda": "label", "clase": CLASE_DW,
                                    "compuesto": "moda anual 2023"},
                       "reductor_zonal": "sum", "crs": "EPSG:4326", "escala_m": ESCALA_CONSTRUIDO},
        "sentinel2": {"coleccion": S2, "filtro_escena": f"CLOUDY_PIXEL_PERCENTAGE < {MAX_NUBES}",
                      "mascara": {"coleccion": CS_PLUS, "banda": CS_BANDA, "umbral": CS_UMBRAL},
                      "compuesto": "mean", "reductor_zonal": "mean", "crs": "EPSG:4326",
                      "escala_m": getattr(a, "escala_s2", None)},
        "reduceRegion": {"tileScale": TILE_SCALE, "bestEffort": False, "maxPixels": 1e13},
        "tareas": tareas or [],
    })
    ruta.write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_piloto(a):
    ee = iniciar(a.proyecto)
    g = cargar_limites(a.limites).set_index("codigo_ine", drop=False)
    ruta = asegurar_carpeta(ee, a.proyecto)
    ya, act = existentes(ee, ruta), tareas_activas_y_costos(ee)
    tres = g.loc[list(PILOTO)]
    fc = coleccion_de(ee, tres)
    print("piloto_viirs:", enviar(ee, a.proyecto, "piloto_viirs", calculo_viirs(ee, fc), ya, act))
    print("piloto_modis:", enviar(ee, a.proyecto, "piloto_modis", calculo_modis(ee, fc), ya, act))
    for codigo, escala in PILOTO_S2:
        uno = g.loc[[codigo]]
        nombre = f"piloto_s2cs_e{escala:03d}_{codigo}"
        calc = calculo_s2(ee, coleccion_de(ee, uno), escala, uno.total_bounds)
        print(f"{nombre}:", enviar(ee, a.proyecto, nombre, calc, ya, act))
    guardar_procedencia(ee, a, "piloto", ["piloto_viirs", "piloto_modis"]
                        + [f"piloto_s2cs_e{e:03d}_{c}" for c, e in PILOTO_S2])


def cmd_estado(a):
    ee = iniciar(a.proyecto)
    while True:
        regs = tareas_activas_y_costos(ee)
        en_curso = sum(r["estado"] in {"PENDING", "RUNNING"} for r in regs.values())
        for nombre, r in sorted(regs.items()):
            if a.prefijo in nombre:
                print(f"{nombre:28} {r['estado']:10} {r['eecu_s'] / 3600:8.3f} EECU-h  {r['error'][:90]}")
        total = sum(r["eecu_s"] for r in regs.values()) / 3600
        print(f"Total listado: {total:.2f} EECU-h de {CUOTA_EECU_H} | En curso: {en_curso}\n")
        if not a.esperar or en_curso == 0:
            return
        time.sleep(120)


def _leer(ee, ruta_asset):
    return [f["properties"] for f in ee.FeatureCollection(ruta_asset).getInfo()["features"]]


def proyectar(costos, km2_total, cuota=CUOTA_EECU_H):
    """Extrapola por km²; es orientativo porque el número de escenas cambia por región."""
    filas = []
    for escala, d in sorted(costos.items()):
        h = d["eecu_s"] / d["km2"] * km2_total / 3600
        filas.append({"escala_m": escala, "km2_piloto": round(d["km2"], 1),
                      "eecu_h_piloto": round(d["eecu_s"] / 3600, 4), "eecu_h_pais": round(h, 1),
                      "meses_de_cuota": round(h / cuota, 2)})
    return pd.DataFrame(filas)


def comparar_escalas(filas):
    """Compara 10 m y 100 m en los municipios medidos con ambas escalas."""
    t = pd.DataFrame(filas).pivot(index="codigo_ine", columns="escala")[["ndvi", "mndwi"]].dropna()
    return pd.DataFrame({
        "ndvi_10m": t[("ndvi", 10)], "ndvi_100m": t[("ndvi", 100)],
        "mndwi_10m": t[("mndwi", 10)], "mndwi_100m": t[("mndwi", 100)],
    }).assign(dif_ndvi=lambda d: d.ndvi_100m - d.ndvi_10m, dif_mndwi=lambda d: d.mndwi_100m - d.mndwi_10m)


def cmd_reporte(a):
    ee = iniciar(a.proyecto)
    g = cargar_limites(a.limites).set_index("codigo_ine")
    regs, ruta = tareas_activas_y_costos(ee), carpeta(a.proyecto)
    ya = existentes(ee, ruta)
    costos, filas, faltan = {}, [], []
    for codigo, escala in PILOTO_S2:
        n = f"piloto_s2cs_e{escala:03d}_{codigo}"
        if n not in ya:
            faltan.append(f"{n}: {regs.get(n, {}).get('estado', 'sin tarea')} {regs.get(n, {}).get('error', '')}")
            continue
        d = costos.setdefault(escala, {"eecu_s": 0.0, "km2": 0.0})
        d["eecu_s"] += regs.get(n, {}).get("eecu_s", 0.0)
        d["km2"] += g.loc[codigo, "area_km2"]
        for p in _leer(ee, f"{ruta}/{n}"):
            filas.append({**p, "escala": escala})
    lineas = [f"Sentinel-2, proyección para {g.area_km2.sum():,.0f} km²:", proyectar(costos, g.area_km2.sum()).to_string(index=False)]
    if {10, 100} <= set(costos):
        lineas += ["", "Diferencia entre escalas:", comparar_escalas(filas).round(5).to_string()]
    lineas += ["", "Imágenes y valores:", pd.DataFrame(filas).to_string(index=False)]
    for var in ("viirs", "modis"):
        n = f"piloto_{var}"
        if n in ya:
            lineas += ["", f"{var.upper()} ({regs.get(n, {}).get('eecu_s', 0) / 3600:.4f} EECU-h):", pd.DataFrame(_leer(ee, f"{ruta}/{n}")).T.to_string()]
        else:
            faltan.append(f"{n}: {regs.get(n, {}).get('estado', 'sin tarea')} {regs.get(n, {}).get('error', '')}")
    if faltan:
        lineas += ["", "Tareas sin resultado:"] + faltan
    SALIDAS.mkdir(exist_ok=True)
    (SALIDAS / "piloto_reporte.txt").write_text("\n".join(lineas), encoding="utf-8")
    print("\n".join(lineas))


def cmd_completo(a):
    g = cargar_limites(a.limites)
    planes = []
    if "viirs" in a.variables:
        planes += [(f"viirs_2023_c{i:02d}", "viirs", p) for i, p in enumerate(dividir(g))]
    if "modis" in a.variables:
        planes += [(f"modis_2023_c{i:02d}", "modis", p) for i, p in enumerate(dividir(g))]
    if "construido" in a.variables:
        planes += [(f"constr_2023_e{ESCALA_CONSTRUIDO:03d}_c{i:03d}", "construido", p)
                   for i, p in enumerate(dividir(g, max_km2=MAX_KM2_S2))]
    if "s2" in a.variables:
        if a.escala_s2 is None:
            sys.exit("Indica --escala-s2 después de revisar el piloto.")
        planes += [(f"s2cs_2023_e{a.escala_s2:03d}_c{i:03d}", "s2", p)
                   for i, p in enumerate(dividir(g, max_km2=MAX_KM2_S2))]
    if a.por_municipio:
        # Parte los lotes indicados en una tarea por municipio. El cálculo de cada municipio es
        # el mismo; solo cambia el tamaño de la tarea. Los nombres conservan el prefijo del lote.
        lotes = {x.strip() for x in a.por_municipio.split(",") if x.strip()}
        nuevos = []
        for nombre, var, p in planes:
            if nombre.rsplit("_", 1)[-1] in lotes:
                nuevos += [(f"{nombre}_m{c}", var, p[p.codigo_ine == c]) for c in p.codigo_ine]
            else:
                nuevos.append((nombre, var, p))
        planes = nuevos
    print(f"Tareas previstas: {len(planes)} | Escala Sentinel-2: {a.escala_s2} | tileScale: {TILE_SCALE}")
    if not a.confirmar:
        sys.exit("No se envió nada. Añade --confirmar para consumir cuota.")
    ee = iniciar(a.proyecto)
    ruta = asegurar_carpeta(ee, a.proyecto)
    ya, act = existentes(ee, ruta), tareas_activas_y_costos(ee)
    conteo, enviadas = {}, []
    for nombre, var, p in planes:
        fc = coleccion_de(ee, p)
        calc = (calculo_viirs(ee, fc) if var == "viirs" else calculo_modis(ee, fc) if var == "modis"
                else calculo_construido(ee, fc, p.total_bounds) if var == "construido"
                else calculo_s2(ee, fc, a.escala_s2, p.total_bounds))
        r = enviar(ee, a.proyecto, nombre, calc, ya, act)
        conteo[r] = conteo.get(r, 0) + 1
        if r == "enviada":
            enviadas.append(nombre)
    print(conteo)
    # Solo se registran las tareas enviadas en esta corrida, con el tileScale que usaron.
    guardar_procedencia(ee, a, "completo", enviadas)


def preparar_viirs(d):
    meses = [c for c in d.columns if c.startswith("viirs_m") and c[7:].isdigit()]
    d["viirs_media_anual"] = d[meses].mean(axis=1)
    d["viirs_max_mensual_zonal"] = d[meses].max(axis=1)
    return d


def preparar_construido(d):
    d["wc_pct"] = d["wc_construido_m2"] / d["wc_valido_m2"] * 100
    d["dw_pct"] = d["dw_construido_m2"] / d["dw_valido_m2"] * 100
    d["dw_obs_media"] = d["dw_obs_m2"] / d["dw_valido_m2"]
    return d


def preparar_modis(d):
    d["modis_auo"] = d["modis_urbano_m2"] / d["modis_valido_m2"]
    return d


def control_calidad(nombre, d, columnas, rangos=None):
    """Devuelve problemas de cobertura, duplicados, nulos y rangos de una tabla municipal."""
    t = [f"\n{nombre}: {len(d)} filas, {d.codigo_ine.nunique()} códigos, {d.codigo_ine.duplicated().sum()} duplicados"]
    for c in columnas:
        if c not in d:
            t.append(f"  {c}: COLUMNA AUSENTE")
            continue
        s = pd.to_numeric(d[c], errors="coerce")
        t.append(f"  {c}: nulos={s.isna().sum()} min={s.min():.5g} media={s.mean():.5g} max={s.max():.5g} ceros={(s == 0).sum()} negativos={(s < 0).sum()}")
        if rangos and c in rangos and ((s < rangos[c][0]) | (s > rangos[c][1])).any():
            t.append(f"  ALERTA: {c} tiene valores fuera de {rangos[c]}")
    if d.codigo_ine.nunique() != 343:
        t.append("  ALERTA: no están los 343 municipios")
    return t


def cmd_descargar(a):
    if a.escala_s2 is None:
        sys.exit("Indica --escala-s2 con la misma escala usada en la corrida.")
    ee = iniciar(a.proyecto)
    g = cargar_limites(a.limites)
    ruta = carpeta(a.proyecto)
    ya = existentes(ee, ruta)
    claves = g[["codigo_ine", "nombre_dep", "nombre_prov", "nombre_mun", "area_km2"]]
    SALIDAS.mkdir(exist_ok=True)
    defin = [
        ("viirs_2023", "viirs_2023_c", preparar_viirs, ["viirs_avg_rad_max", "viirs_media_anual", "viirs_max_mensual_zonal", "viirs_anual_masked", "viirs_cf_cvg_suma"], None),
        (f"sentinel2_2023_e{a.escala_s2:03d}", f"s2cs_2023_e{a.escala_s2:03d}_c", None, ["ndvi", "mndwi", "obs_validas", "n_imagenes", "n_escenas"], {"ndvi": (-1, 1), "mndwi": (-1, 1)}),
        ("modis_2023", "modis_2023_c", preparar_modis, ["modis_auo", "modis_urbano_m2", "modis_valido_m2"], {"modis_auo": (0, 1)}),
        ("construido_2023", f"constr_2023_e{ESCALA_CONSTRUIDO:03d}_c", preparar_construido,
         ["wc_pct", "dw_pct", "dw_obs_media", "wc_valido_m2", "dw_valido_m2"], {"wc_pct": (0, 100), "dw_pct": (0, 100)}),
    ]
    qa = []
    for salida, prefijo, preparar, cols, rangos in defin:
        partes = sorted(n for n in ya if n.startswith(prefijo))
        if not partes:
            qa.append(f"\n{salida}: SIN RESULTADOS")
            continue
        d = pd.DataFrame([p for n in partes for p in _leer(ee, f"{ruta}/{n}")])
        d = preparar(d) if preparar else d
        qa += control_calidad(salida, d, cols, rangos)
        claves.merge(d, on="codigo_ine", how="left").to_csv(SALIDAS / f"{salida}.csv", index=False, encoding="utf-8")
    (SALIDAS / "control_calidad.txt").write_text("\n".join(qa), encoding="utf-8")
    guardar_procedencia(ee, a, "descargar")
    print("\n".join(qa))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("comando", choices=["validar", "conexion", "piloto", "estado", "reporte", "completo", "descargar"])
    p.add_argument("--proyecto", default=PROYECTO)
    p.add_argument("--limites", default=LIMITES)
    p.add_argument("--escala-s2", type=int)
    p.add_argument("--variables", default="viirs,modis,s2")
    p.add_argument("--confirmar", action="store_true")
    p.add_argument("--esperar", action="store_true")
    p.add_argument("--prefijo", default="")
    p.add_argument("--por-municipio", default="", help="Lotes a partir por municipio, p. ej. c028")
    p.add_argument("--tile-scale", type=int, help="Sube tileScale si Earth Engine se queda sin memoria")
    a = p.parse_args(argv)
    if a.tile_scale:
        globals()["TILE_SCALE"] = a.tile_scale
    globals()[f"cmd_{a.comando}"](a)


if __name__ == "__main__":
    main()
