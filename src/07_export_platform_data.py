"""Export verified stage outputs as JSON consumed by the web platform."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'platform'/'data';DATA.mkdir(parents=True,exist_ok=True)
def dump(name,obj): (DATA/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
overview=pd.read_csv(ROOT/'outputs'/'stage2_spark'/'01_market_overview.csv').iloc[0].to_dict(); dump('overview.json',overview)
yearly=pd.read_csv(ROOT/'outputs'/'stage2_spark'/'02_yearly_market_statistics.csv');dump('yearly_market.json',yearly[yearly.year.between(2015,2025)].to_dict(orient='records'))
risk=pd.read_csv(ROOT/'outputs'/'stage4_risk_monitoring'/'01_top20_risk_watchlist.csv');dump('risk_watchlist.json',risk.to_dict(orient='records'))
metrics=pd.read_csv(ROOT/'outputs'/'stage6_model_evaluation'/'01_model_metrics.csv');dump('model_metrics.json',metrics.to_dict(orient='records'))
pred=pd.read_csv(ROOT/'outputs'/'stage6_model_evaluation'/'02_test_predictions.csv');dump('model_predictions.json',pred.groupby('model',group_keys=False).tail(160).to_dict(orient='records'))
print('PLATFORM_DATA_READY',len(yearly),len(risk),len(metrics),len(pred))
