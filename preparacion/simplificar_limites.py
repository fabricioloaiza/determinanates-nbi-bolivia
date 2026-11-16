"""Simplifica los límites (tolerancia 400 o 700 m) para mapas; no usar para calcular vecinos.

Uso: python simplificar_limites.py <municipios_bolivia_2024_detalle_shp.zip> <carpeta_salida>
"""
import geopandas as gpd,sys,os
src,out=sys.argv[1:3]
g=gpd.read_file('zip://'+src).to_crs(4326).rename(columns={'nombre_pro':'nombre_prov'})
g['codigo_ine']=g.codigo_ine.astype(str).str.zfill(6)
aeqd='+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs'
for tol in [400,700]:
    s=g.to_crs(aeqd); s['geometry']=s.geometry.simplify(tol,preserve_topology=True); s=s.to_crs(4326)
    p=f'{out}/municipios_simplificado.geojson'
    s[['codigo_ine','nombre_dep','nombre_prov','nombre_mun','geometry']].sort_values('codigo_ine').to_file(p,driver='GeoJSON',COORDINATE_PRECISION=4)
    print(tol,os.path.getsize(p),'validos',s.is_valid.sum(),'vacios',s.is_empty.sum())
    if os.path.getsize(p)<700000: break
