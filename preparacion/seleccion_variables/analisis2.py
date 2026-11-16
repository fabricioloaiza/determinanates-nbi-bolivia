"""Compara versiones de VIIRS (A-D) y tratamientos de ceros de MODIS frente al NBI (MCO de referencia, HC1).

Respalda la decisión del 11/11/2026: VIIRS media anual en log y reemplazo de MODIS.
"""
import pandas as pd,numpy as np,sys,warnings
warnings.filterwarnings('ignore')
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor as vif
from scipy import stats
x=pd.read_csv(sys.argv[1],dtype={'codigo_ine':str})
pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
def ols(df,cols):
    X=sm.add_constant(df[cols]); r=sm.OLS(df.NBI,X).fit(cov_type='HC1')
    V=[vif(X.values,i) for i in range(1,X.shape[1])]
    return r,dict(zip(cols,V))
# VIIRS
opts={'A max anual por píxel (Peñafiel), log':np.log(x.viirs_avg_rad_max),
      'B media anual de 12 meses, log':np.log(x.viirs_media_anual),
      'C máximo de medias mensuales, log':np.log(x.viirs_max_mensual_zonal),
      'D VNL enmascarado, asinh':np.arcsinh(x.viirs_anual_masked)}
rows=[]
for k,s in opts.items():
    d=x.assign(V=s, MOD=x.modis_auo*100)
    r,V=ols(d,['V','ndvi','mndwi','TO','MOD'])
    raw={'A':x.viirs_avg_rad_max,'B':x.viirs_media_anual,'C':x.viirs_max_mensual_zonal,'D':x.viirs_anual_masked}[k[0]]
    rows.append({'opción':k,'ceros':int((raw==0).sum()),'casi cero (<0,05)':int((raw<0.05).sum()),'asimetría transf.':round(stats.skew(s),2),
     'Spearman con NBI':round(stats.spearmanr(raw,x.NBI)[0],2),'Spearman con NDVI':round(stats.spearmanr(raw,x.ndvi)[0],2),
     'coef. en MCO':round(r.params['V'],2),'t (HC1)':round(r.tvalues['V'],2),'R² aj.':round(r.rsquared_adj,3),'VIF':round(V['V'],2)})
print(pd.DataFrame(rows).to_string(index=False))
# partial: lights in vegetated lowlands: compare max vs mean ratio by NDVI tercile
x['ratio_max_media']=x.viirs_avg_rad_max/x.viirs_media_anual
print('\nratio max/media por tercil de NDVI:',x.groupby(pd.qcut(x.ndvi,3,labels=['bajo','medio','alto'])).ratio_max_media.median().round(2).to_dict())
# MODIS
V=np.log(x.viirs_media_anual); pos=x.modis_auo>0; minpos=x.modis_auo[pos].min()
print('\nmin auo positivo',minpos, 'n pos',pos.sum())
mopts={}
mopts['1 nivel (% urbano)']=(x,{'M':x.modis_auo*100})
mopts['2a log(auo+1e-4)']=(x,{'M':np.log(x.modis_auo+1e-4)})
mopts['2b log(auo+1e-3)']=(x,{'M':np.log(x.modis_auo+1e-3)})
mopts['3 asinh(% urbano)']=(x,{'M':np.arcsinh(x.modis_auo*100)})
mopts['4 dos partes: dummy + log(auo) si >0']=(x,{'M':np.where(pos,np.log(x.modis_auo.where(pos,1)),0),'Mdum':pos.astype(float)})
xp=x[pos]
mopts['5 eliminar ceros, log(auo) (Peñafiel)']=(xp,{'M':np.log(xp.modis_auo)})
mopts['6 sin MODIS']=(x,{})
rows=[]
for k,(d,add) in mopts.items():
    d=d.assign(V=np.log(d.viirs_media_anual),**add)
    cols=['V','ndvi','mndwi','TO']+list(add)
    r,VV=ols(d,cols)
    row={'opción':k,'n':len(d),'R² aj.':round(r.rsquared_adj,3)}
    if 'M' in add:
        row.update({'coef. M':round(r.params['M'],3),'t M':round(r.tvalues['M'],2),'VIF M':round(VV['M'],2),
                    'Spearman M–VIIRS':round(stats.spearmanr(d['M'],d.V)[0],2)})
    if 'Mdum' in add: row.update({'coef. dummy':round(r.params['Mdum'],2),'t dummy':round(r.tvalues['Mdum'],2)})
    row.update({'coef. VIIRS':round(r.params['V'],2),'t VIIRS':round(r.tvalues['V'],2)})
    rows.append(row)
print(pd.DataFrame(rows).to_string(index=False))
# depts of dropped zeros
print('\nceros MODIS por departamento:',x[~pos].Departamento.value_counts().to_dict())
print('NBI media con MODIS=0 vs >0:',round(x[~pos].NBI.mean(),1),round(x[pos].NBI.mean(),1))
print('Spearman NBI con auo:',round(stats.spearmanr(x.modis_auo,x.NBI)[0],2))
