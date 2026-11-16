"""Une la base del INE (NBI, TO) con los CSV satelitales por codigo_ine.

Uso: python analisis1.py <Base_INE.xlsx> <tabla_municipios_ine.csv> <carpeta_resultados> <salida.csv>
"""
import pandas as pd,numpy as np,unicodedata,re,sys
from scipy import stats
F,T,D,OUT=sys.argv[1:5]
def n(s):
    s=str(s or '').strip().lower().replace('tioca','tioc-')
    s=''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
b=pd.read_excel(F,sheet_name='Base')
b['TO']=b['Población ocupada']/(b['PEA']+b['Población inactiva'])*100
b['NBI']=b['Población pobre NBI']/b['Población de referencia NBI']*100
t=pd.read_csv(T,dtype=str)
b['k']=[ (n(a),n(p),n(m)) for a,p,m in zip(b.Departamento,b.Provincia,b['Municipio/TIOC'])]
t['k']=[ (n(a),n(p),n(m)) for a,p,m in zip(t.ine_departamento,t.ine_provincia,t.ine_municipio)]
b=b.merge(t[['k','codigo_ine']],on='k',how='left')
print('sin codigo',b.codigo_ine.isna().sum(), 'n',len(b))
v=pd.read_csv(D+'/viirs_2023.csv',dtype={'codigo_ine':str})
s=pd.read_csv(D+'/sentinel2_2023_e010.csv',dtype={'codigo_ine':str})
m=pd.read_csv(D+'/modis_2023.csv',dtype={'codigo_ine':str})
x=(b[['codigo_ine','Departamento','Municipio/TIOC','NBI','TO','Población total']]
   .merge(v[['codigo_ine','area_km2','viirs_avg_rad_max','viirs_media_anual','viirs_max_mensual_zonal','viirs_anual_masked']],on='codigo_ine')
   .merge(s[['codigo_ine','ndvi','mndwi','obs_validas']],on='codigo_ine').merge(m[['codigo_ine','modis_auo']],on='codigo_ine'))
print('filas',len(x), x.isna().sum().sum())
print('chequeo NBI media/sd/min/max',round(x.NBI.mean(),2),round(x.NBI.std(),2),round(x.NBI.min(),2),round(x.NBI.max(),2),' TO',round(x.TO.mean(),2),round(x.TO.std(),2))
x.to_csv(OUT,index=False)
