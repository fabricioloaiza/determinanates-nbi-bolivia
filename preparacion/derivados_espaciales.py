"""Calcula centroides (lon/lat y azimutal equidistante), vecinos tipo reina y un GeoJSON simplificado.

Uso: python derivados_espaciales.py <municipios_bolivia_2024_detalle_shp.zip> <carpeta_salida>
Nota: Coipasa (040902) queda como isla en la matriz tipo reina.
"""
import geopandas as gpd,pandas as pd,sys,json
from libpysal.weights import Queen,Rook
src,out=sys.argv[1:3]
g=gpd.read_file('zip://'+src).to_crs(4326)
g=g.rename(columns={'nombre_pro':'nombre_prov'}); g['codigo_ine']=g.codigo_ine.astype(str).str.zfill(6)
g=g.sort_values('codigo_ine').reset_index(drop=True)
aeqd='+proj=aeqd +lat_0=-16.5 +lon_0=-64.5 +datum=WGS84 +units=m +no_defs'
gp=g.to_crs(aeqd)
c=gp.geometry.centroid; cg=gpd.GeoSeries(c,crs=aeqd).to_crs(4326)
pd.DataFrame({'codigo_ine':g.codigo_ine,'nombre_mun':g.nombre_mun,'lon':cg.x.round(6),'lat':cg.y.round(6),'x_aeqd_m':c.x.round(1),'y_aeqd_m':c.y.round(1)}).to_csv(out+'/centroides_municipios.csv',index=False)
w=Queen.from_dataframe(g,ids=g.codigo_ine.tolist(),use_index=False) if False else Queen.from_dataframe(g.set_index('codigo_ine'),use_index=True)
print('Queen: islas',w.islands,'componentes',w.n_components,'vecinos medios',round(w.mean_neighbors,2),'min',w.min_neighbors,'max',w.max_neighbors)
pd.DataFrame([(i,j) for i,ns in w.neighbors.items() for j in ns],columns=['codigo_ine','vecino']).to_csv(out+'/vecinos_reina.csv',index=False)
s=gp.copy(); s['geometry']=s.geometry.simplify(150,preserve_topology=True); s=s.to_crs(4326)
s[['codigo_ine','nombre_dep','nombre_prov','nombre_mun','geometry']].to_file(out+'/municipios_simplificado.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
print('validos simplificado',s.is_valid.sum())
