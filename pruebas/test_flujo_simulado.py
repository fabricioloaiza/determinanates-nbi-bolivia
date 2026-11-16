"""Prueba la lógica del script con un Earth Engine simulado; no valida cálculos del servidor."""
import sys,types,importlib.util,tempfile,os,re
from unittest.mock import MagicMock
import pandas as pd
P=sys.argv[1]
fake=MagicMock(name='ee'); fake.EEException=Exception
assets=set(); ops=[]; started=[]
fake.data.getAsset.side_effect=Exception('no')
fake.data.listAssets.side_effect=lambda q:{'assets':[{'name':f"{q['parent']}/{a}"} for a in assets]}
fake.data.listOperations.side_effect=lambda:list(ops)
def toAsset(collection,description,assetId):
    t=MagicMock(); 
    def st():
        started.append(description); assets.add(description); ops.append({'metadata':{'description':description,'state':'SUCCEEDED','batchEecuUsageSeconds':3600*0.01}})
    t.start.side_effect=st; return t
fake.batch.Export.table.toAsset.side_effect=toAsset
def fc(a):
    o=MagicMock(); name=a.split('/')[-1] if isinstance(a,str) else ''
    def gi():
        if name.startswith('piloto_s2cs'):
            cod=name[-6:]; e=int(re.search(r'e(\d+)_',name).group(1))
            return {'features':[{'properties':{'codigo_ine':cod,'ndvi':.4+e/10000,'mndwi':-.3,'n_imagenes':50,'n_escenas':60,'obs_validas':12.}}]}
        if name.startswith('piloto_viirs') or name.startswith('piloto_modis'):
            return {'features':[{'properties':{'codigo_ine':c,'x':1.0}} for c in ['031404','030101','080801']]}
        cods=SP[name]
        if name.startswith('viirs'): pr=lambda c:{**{f'viirs_m{m:02d}':float(m) for m in range(1,13)},'viirs_avg_rad_max':12.,'viirs_anual_masked':3.,'viirs_cf_cvg_suma':100.}
        elif name.startswith('modis'): pr=lambda c:{'modis_urbano_m2':0. if c.endswith('1') else 5.,'modis_valido_m2':10.}
        else: pr=lambda c:{'ndvi':.5,'mndwi':-.2,'n_imagenes':30,'n_escenas':40,'obs_validas':9.}
        return {'features':[{'properties':{'codigo_ine':c,**pr(c)}} for c in cods]}
    o.getInfo.side_effect=gi; return o
fake.FeatureCollection.side_effect=fc
sys.modules['ee']=fake
spec=importlib.util.spec_from_file_location('x',P+'/extraccion_gee_2023.py'); x=importlib.util.module_from_spec(spec); spec.loader.exec_module(x)
tmp=tempfile.mkdtemp(); x.SALIDAS=x.Path(tmp)
g=x.cargar_limites()
gr=x.dividir(g); s2=x.dividir(g,max_km2=x.MAX_KM2_S2)
assert sum(map(len,gr))==343 and sum(map(len,s2))==343
assert sorted(c for p in s2 for c in p.codigo_ine)==sorted(g.codigo_ine)
import json
assert max(sum(len(json.dumps(x.geojson_de(f))) for f in p.geometry) for p in gr)<=x.MAX_BYTES
assert all(len(p)==1 or p.area_km2.sum()<=x.MAX_KM2_S2 for p in s2)
print('grupos',len(gr),len(s2),'mayor S2 km2',round(max(p.area_km2.sum() for p in s2)))
SP={}
for i,p in enumerate(gr): SP[f'viirs_2023_c{i:02d}']=list(p.codigo_ine); SP[f'modis_2023_c{i:02d}']=list(p.codigo_ine)
for i,p in enumerate(s2): SP[f's2cs_2023_e100_c{i:03d}']=list(p.codigo_ine)
x.main(['piloto']); assert len(started)==7, started
n=len(started); x.main(['piloto']); assert len(started)==n,'reanudar no debe duplicar'
x.main(['reporte'])
x.main(['completo','--escala-s2','100','--confirmar']); print('tareas totales',len(started))
try:
    x.main(['completo','--variables','s2']); raise SystemExit('debio fallar')
except SystemExit as e: print('sin escala:',e)
try:
    k=len(started); x.main(['completo','--escala-s2','100'])
except SystemExit as e: print('sin confirmar:',e); assert len(started)==k
x.main(['descargar','--escala-s2','100'])
for f in sorted(os.listdir(tmp)): print(f)
v=pd.read_csv(tmp+'/viirs_2023.csv',dtype={'codigo_ine':str}); assert len(v)==343 and v.codigo_ine.nunique()==343 and v.viirs_media_anual.eq(6.5).all() and v.viirs_max_mensual_zonal.eq(12).all()
m=pd.read_csv(tmp+'/modis_2023.csv',dtype={'codigo_ine':str}); assert set(m.modis_auo)=={0.,.5}
assert v.codigo_ine.iloc[0]=='010101'
q=x.control_calidad('t',pd.DataFrame({'codigo_ine':['1','1'],'ndvi':[2,None]}),['ndvi','zz'],{'ndvi':(-1,1)}); print(q)
print('OK')
