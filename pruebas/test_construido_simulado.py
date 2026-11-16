"""Prueba simulada del plan de tareas de cobertura construida.

Uso: python test_construido_simulado.py <carpeta_extraccion>
"""
import sys,importlib.util,tempfile,os
from unittest.mock import MagicMock
import pandas as pd
P=sys.argv[1]
fake=MagicMock(); fake.EEException=Exception; sys.modules['ee']=fake
spec=importlib.util.spec_from_file_location('x',P+'/extraccion_gee_2023.py'); x=importlib.util.module_from_spec(spec); spec.loader.exec_module(x)
sent=[]
x.enviar=lambda ee,pr,n,fc,ya,act: sent.append(n) or 'enviada'
x.iniciar=lambda p: fake; x.existentes=lambda ee,r:set(); x.tareas_activas_y_costos=lambda ee:{}; x.guardar_procedencia=lambda *a,**k:None
x.main(['completo','--variables','construido','--confirmar'])
print(len(sent),sent[:2],sent[-1])
assert all(n.startswith('constr_2023_e010_c') for n in sent)
d=pd.DataFrame({'codigo_ine':['1'],'wc_construido_m2':[5.],'wc_valido_m2':[100.],'dw_construido_m2':[2.],'dw_valido_m2':[50.],'dw_obs_m2':[1000.]})
print(x.preparar_construido(d)[['wc_pct','dw_pct','dw_obs_media']].values.tolist())
# real ee expression build check
import importlib; sys.modules.pop('ee')
import ee
spec=importlib.util.spec_from_file_location('y',P+'/extraccion_gee_2023.py'); y=importlib.util.module_from_spec(spec); spec.loader.exec_module(y)
g=y.cargar_limites().head(2)
try:
    fc=y.coleccion_de(ee,g); c=y.calculo_construido(ee,fc,g.total_bounds); print('expresión construida:',type(c).__name__)
except Exception as e: print('build error',type(e).__name__,e)
