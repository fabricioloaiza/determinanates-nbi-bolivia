"""Prueba simulada de --por-municipio y --tile-scale.

Uso: python test_division_lotes.py <carpeta_extraccion>
"""
import sys,importlib.util
from unittest.mock import MagicMock
P=sys.argv[1]
fake=MagicMock(); fake.EEException=Exception; sys.modules['ee']=fake
spec=importlib.util.spec_from_file_location('x',P+'/extraccion_gee_2023.py'); x=importlib.util.module_from_spec(spec); spec.loader.exec_module(x)
g=x.cargar_limites(); s2=x.dividir(g,max_km2=x.MAX_KM2_S2)
print('lotes S2',len(s2),'c028:',list(s2[28].nombre_mun))
sent=[]
x.enviar=lambda ee,pr,n,fc,ya,act: sent.append(n) or 'enviada'
x.iniciar=lambda p: fake; x.existentes=lambda ee,r:set(); x.tareas_activas_y_costos=lambda ee:{}; x.guardar_procedencia=lambda *a,**k:None
x.main(['completo','--variables','s2','--escala-s2','10','--por-municipio','c028','--tile-scale','8','--confirmar'])
print([n for n in sent if 'c028' in n], len(sent), x.TILE_SCALE)
assert all(n.startswith('s2cs_2023_e010_c') for n in sent)
