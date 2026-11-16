"""Evalúa la cobertura construida (WorldCover, Dynamic World): salares, forma funcional y relación con VIIRS.

Uso: python analisis3.py <base_unida.csv> <construido_2023.csv> <salida.csv>
"""
import pandas as pd,numpy as np,sys,warnings
warnings.filterwarnings('ignore')
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
from scipy import stats
x=pd.read_csv(sys.argv[1],dtype={'codigo_ine':str})
c=pd.read_csv(sys.argv[2],dtype={'codigo_ine':str})
x=x.merge(c[['codigo_ine','wc_pct','dw_pct','dw_obs_media','wc_valido_m2','dw_valido_m2']],on='codigo_ine')
print('n',len(x))
pd.set_option('display.width',250)
for v in ['wc_pct','dw_pct']:
    print(v,'Spearman NBI',round(stats.spearmanr(x[v],x.NBI)[0],2),'VIIRS',round(stats.spearmanr(x[v],x.viirs_media_anual)[0],2),'NDVI',round(stats.spearmanr(x[v],x.ndvi)[0],2),'skew',round(stats.skew(x[v]),2),'skew log',round(stats.skew(np.log(x[v])),2))
# salares / altiplano check
sal=['Uru Chipaya (Nación Originaria Uru Chipaya)','Tahua','Llica','Colcha "K"','Esmeralda','Cruz de Machacamarca','Yunguyo del Litoral','Sabaya','Coipasa','San Pablo','Uyuni','Salinas de Garci Mendoza (Autonomía Indígena Originario Campesina de Salinas)']
s=x[x['Municipio/TIOC'].isin(sal)|x['Municipio/TIOC'].str.contains('Chipaya|Salinas|Colcha',regex=True)]
print(s[['Municipio/TIOC','wc_pct','dw_pct','modis_auo','viirs_media_anual','NBI']].round(3).to_string(index=False))
x['ratio_dw_wc']=x.dw_pct/x.wc_pct
print('\nratio DW/WC mediana',round(x.ratio_dw_wc.median(),2),'por dep:',x.groupby('Departamento').ratio_dw_wc.median().round(2).to_dict())
print('top ratio:',x.nlargest(8,'ratio_dw_wc')[['Municipio/TIOC','Departamento','wc_pct','dw_pct']].round(3).values.tolist())
print('top wc:',x.nlargest(6,'wc_pct')[['Municipio/TIOC','wc_pct','dw_pct']].round(2).values.tolist())
print('bottom wc:',x.nsmallest(5,'wc_pct')[['Municipio/TIOC','wc_pct','dw_pct']].round(4).values.tolist())
# OLS ref with VIIRS B
rows=[]
def run(name,M):
    d=x.assign(V=np.log(x.viirs_media_anual),M=M)
    X=sm.add_constant(d[['V','ndvi','mndwi','TO','M']]); r=sm.OLS(d.NBI,X).fit(cov_type='HC1')
    V=[vif(X.values,i) for i in range(1,X.shape[1])]
    rows.append({'opción':name,'coef M':round(r.params['M'],3),'t M':round(r.tvalues['M'],2),'VIF M':round(V[-1],2),'VIF VIIRS':round(V[0],2),'coef VIIRS':round(r.params['V'],2),'t VIIRS':round(r.tvalues['V'],2),'R² aj':round(r.rsquared_adj,3)})
run('WC nivel (%)',x.wc_pct); run('WC log',np.log(x.wc_pct)); run('WC asinh',np.arcsinh(x.wc_pct))
run('DW nivel (%)',x.dw_pct); run('DW log',np.log(x.dw_pct)); run('DW asinh',np.arcsinh(x.dw_pct))
print(pd.DataFrame(rows).to_string(index=False))
# corr between log wc and log viirs
print('Pearson logWC-logVIIRS',round(np.corrcoef(np.log(x.wc_pct),np.log(x.viirs_media_anual))[0,1],2))
# without VIIRS
d=x.assign(M=np.log(x.wc_pct)); r=sm.OLS(d.NBI,sm.add_constant(d[['M','ndvi','mndwi','TO']])).fit(cov_type='HC1'); print('sin VIIRS: coef logWC',round(r.params['M'],2),'t',round(r.tvalues['M'],2))
x.to_csv(sys.argv[3],index=False)
