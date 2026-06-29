from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs'/'stage6_model_evaluation'
plt.rcParams.update({'font.sans-serif':['Microsoft YaHei','SimHei','Arial'],'axes.unicode_minus':False})
m=pd.read_csv(OUT/'01_model_metrics.csv');p=pd.read_csv(OUT/'02_test_predictions.csv');p.trade_date=pd.to_datetime(p.trade_date)
fig,ax=plt.subplots(figsize=(10,5));actual=p[p.model=='linear_regression'].tail(160);ax.plot(actual.trade_date,actual.actual,color='#222',lw=2.3,label='真实值');colors={'linear_regression':'#1769e0','random_forest':'#ee7b30','ARIMA(5,1,0)':'#18a999'}
for n,g in p.groupby('model'):g=g.tail(160);ax.plot(g.trade_date,g.prediction,lw=1.6,color=colors[n],label=n)
ax.legend(frameon=False,ncol=2);ax.set_title('浦发银行：三模型测试集预测对比');ax.set_ylabel('次日收盘价（元）');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'04_three_model_prediction.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(figsize=(7,4.5));ax.bar(m.model,m.rmse,color=['#1769e0','#ee7b30','#18a999']);ax.set_title('三模型 RMSE 对比（越低越好）');ax.set_ylabel('RMSE');ax.grid(axis='y',alpha=.2);fig.tight_layout();fig.savefig(OUT/'05_three_model_rmse.png',dpi=160);plt.close(fig)
