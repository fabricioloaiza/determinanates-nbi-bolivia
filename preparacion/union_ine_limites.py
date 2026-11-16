"""Une los límites municipales (codigo_ine) con POBREZA.xlsx del INE por departamento, provincia y nombre.

Uso: python union_ine_limites.py <carpeta_con_POBREZA.xlsx> <municipios_bolivia_2024.csv> <salida.csv>
Genera tabla_municipios_ine.csv (343 municipios, NBI 2024 y población de referencia).
"""
import openpyxl,sys,csv,unicodedata,re,os,statistics as st
ine,muni,out=sys.argv[1:4]
def n(s):
    s=str(s or '').strip().lower().replace('tioca','tioc-')
    s=''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
wb=openpyxl.load_workbook(os.path.join(ine,'POBREZA.xlsx'),read_only=True,data_only=True)
rows=list(wb['2'].iter_rows(values_only=True))
m=[r for r in rows[8:] if r[2]=='Municipio' and r[6] and n(r[6]) not in('urbana','rural')]
capa={(n(r['nombre_dep']),n(r['nombre_prov']),n(r['nombre_mun'])):r for r in csv.DictReader(open(muni,encoding='utf-8'))}
sal=[]
for r in m:
    c=capa[(n(r[3]),n(r[4]),n(r[5]))]
    sal.append(dict(codigo_ine=c['codigo_ine'],nombre_dep=c['nombre_dep'],nombre_prov=c['nombre_prov'],nombre_mun=c['nombre_mun'],ine_departamento=r[3],ine_provincia=r[4],ine_municipio=str(r[5]).strip(),poblacion_referencia_2024=r[15],nbi_2024=r[19]))
sal.sort(key=lambda x:x['codigo_ine'])
with open(out,'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=sal[0].keys()); w.writeheader(); w.writerows(sal)
v=[x['nbi_2024'] for x in sal]
print(len(sal),len({x['codigo_ine'] for x in sal}),'NBI media',round(st.mean(v),2),'sd',round(st.stdev(v),2),'min',round(min(v),2),'max',round(max(v),2))
print('pop',sum(x['poblacion_referencia_2024'] for x in sal))
print([ (x['codigo_ine'],x['ine_municipio']) for x in sal if 'tioc' in n(x['ine_municipio'])])
print([ (x['codigo_ine'],x['nombre_mun'],x['ine_municipio']) for x in sal if n(x['nombre_mun'])!=n(x['ine_municipio'])][:5])
print(next(x for x in sal if x['codigo_ine']=='010101'))
