"""Influencia de los municipios más urbanos y correlaciones parciales (nivel frente a log de WorldCover).
"""
import pandas as pd,numpy as np,sys,warnings
warnings.filterwarnings('ignore')
import statsmodels.api as sm
x=pd.read_csv(sys.argv[1],dtype={'codigo_ine':str})
x['V']=np.log(x.viirs_media_anual)
def fit(d,M):
    d=d.assign(M=M(d)); X=sm.add_constant(d[['V','ndvi','mndwi','TO','M']]); return sm.OLS(d.NBI,X).fit()
r=fit(x,lambda d:d.wc_pct); inf=r.get_influence(); cd=pd.Series(inf.cooks_distance[0],index=x['Municipio/TIOC'])
print('Cook top (nivel):',cd.nlargest(6).round(3).to_dict(), ' umbral 4/n=',round(4/len(x),3))
for k in [0,5,10]:
    d=x.drop(x.wc_pct.nlargest(k).index) if k else x
    rn=fit(d,lambda d:d.wc_pct).get_robustcov_results('HC1'); rl=fit(d,lambda d:np.log(d.wc_pct)).get_robustcov_results('HC1')
    print(f'sin los {k} más urbanos: nivel coef {rn.params[-1]:.2f} t {rn.tvalues[-1]:.2f} | log coef {rl.params[-1]:.2f} t {rl.tvalues[-1]:.2f} | VIIRS en log-log t {rl.tvalues[1]:.2f}')
r2=fit(x,lambda d:np.log(d.wc_pct)); cd2=pd.Series(r2.get_influence().cooks_distance[0],index=x['Municipio/TIOC']); print('Cook top (log):',cd2.nlargest(4).round(3).to_dict())
# partial correlation NBI~V | logWC & controls
from numpy.linalg import lstsq
Z=sm.add_constant(pd.DataFrame({'M':np.log(x.wc_pct),'ndvi':x.ndvi,'mndwi':x.mndwi,'TO':x.TO}))
ry=x.NBI-Z@lstsq(Z,x.NBI,rcond=None)[0]; rv=x.V-Z@lstsq(Z,x.V,rcond=None)[0]
print('corr parcial NBI-VIIRS | logWC y controles:',round(np.corrcoef(ry,rv)[0,1],3))
Z2=sm.add_constant(pd.DataFrame({'V':x.V,'ndvi':x.ndvi,'mndwi':x.mndwi,'TO':x.TO}))
ry2=x.NBI-Z2@lstsq(Z2,x.NBI,rcond=None)[0]; rm=np.log(x.wc_pct)-Z2@lstsq(Z2,np.log(x.wc_pct),rcond=None)[0]
print('corr parcial NBI-logWC | VIIRS y controles:',round(np.corrcoef(ry2,rm)[0,1],3))
