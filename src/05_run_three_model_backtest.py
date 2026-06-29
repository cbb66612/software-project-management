"""Run LR, ARIMA and RF on the unified stage-5 split."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from statsmodels.tsa.arima.model import ARIMA

ROOT=Path(__file__).resolve().parents[1]; IN=ROOT/'outputs'/'stage5_model_dataset'; OUT=ROOT/'outputs'/'stage6_model_evaluation'
FEATURES=['close','lag_close_1','lag_close_5','ma5','volume','amount','turnover','pct_change']
def scores(name,y,p): return {'model':name,'mae':mean_absolute_error(y,p),'rmse':mean_squared_error(y,p)**.5,'r2':r2_score(y,p)}
def main():
 OUT.mkdir(parents=True,exist_ok=True);tr=pd.read_csv(IN/'01_train_set.csv');te=pd.read_csv(IN/'02_test_set.csv');ytr=tr.target_next_close;yte=te.target_next_close
 models={'linear_regression':LinearRegression(),'random_forest':RandomForestRegressor(n_estimators=200,max_depth=8,random_state=42,n_jobs=-1)}; rows=[];frames=[]
 for n,m in models.items():
  m.fit(tr[FEATURES],ytr);p=m.predict(te[FEATURES]);rows.append(scores(n,yte,p));frames.append(pd.DataFrame({'trade_date':te.trade_date,'actual':yte,'prediction':p,'model':n}))
 # ARIMA uses identical training/test time ranges; order selected as a restrained stationary benchmark.
 ar=ARIMA(ytr,order=(5,1,0)).fit();ap=ar.forecast(steps=len(te));rows.append(scores('ARIMA(5,1,0)',yte,ap));frames.append(pd.DataFrame({'trade_date':te.trade_date,'actual':yte,'prediction':ap,'model':'ARIMA(5,1,0)'}))
 metric=pd.DataFrame(rows).sort_values('rmse');metric.to_csv(OUT/'01_model_metrics.csv',index=False,encoding='utf-8-sig');pd.concat(frames).to_csv(OUT/'02_test_predictions.csv',index=False,encoding='utf-8-sig')
 report='# 阶段 6：三模型回测结论\n\n'+metric.to_markdown(index=False)+'\n\n说明：三模型使用同一时间顺序划分；指标越低表示误差越小，R² 越高表示拟合度越好。\n';(OUT/'03_backtest_report.md').write_text(report,encoding='utf-8');print(metric.to_string(index=False))
if __name__=='__main__':main()
