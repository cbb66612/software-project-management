import csv,json
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession,functions as F
ROOT=Path(__file__).resolve().parents[1]
def cfg():
 c=json.loads((ROOT/'config.json').read_text(encoding='utf8'))
 for k in ('cleaned_data_dir','audit_data_dir','event_data_dir','output_data_dir','platform_data_dir','reports_dir'):
  p=Path(c[k]);c[k]=p if p.is_absolute() else ROOT/p
 return c
def main():
 c=cfg();s=SparkSession.builder.appName('AShare-Event-Analysis').master('local[*]').getOrCreate();d=s.read.parquet(str(c['cleaned_data_dir']/'stock_daily_cleaned.parquet'));daily=d.groupBy('trade_date').agg(F.avg('pct_change').alias('avg_market_return'),F.stddev_samp('pct_change').alias('volatility'),F.avg(F.when(F.col('pct_change')>0,1).otherwise(0)).alias('up_ratio'),F.sum('amount').alias('total_amount'),F.sum(F.when(F.abs('pct_change')>30,1).otherwise(0)).alias('extreme_return_count'),F.sum(F.when(F.abs('pct_change')>10,1).otherwise(0)).alias('high_risk_signal_count')).orderBy('trade_date').toPandas();events=list(csv.DictReader(open(c['event_data_dir']/'event_library.csv',encoding='utf8')));rows=[]
 for e in events:
  ed=datetime.fromisoformat(e['event_date']).date(); idx=(daily.trade_date-datetime.combine(ed,datetime.min.time()).date()).abs().idxmin();w=daily.iloc[max(0,idx-5):idx+6]; score=min(100,round(abs(w.avg_market_return.mean())*10+w.volatility.mean()*10+w.extreme_return_count.sum()/10,1));level='极高影响' if score>=80 else '高影响' if score>=60 else '中等影响' if score>=30 else '低影响';rows.append({**e,'window_start':str(w.trade_date.iloc[0]),'window_end':str(w.trade_date.iloc[-1]),'affected_trade_days':len(w),'avg_market_return':w.avg_market_return.mean(),'volatility':w.volatility.mean(),'up_ratio':w.up_ratio.mean(),'total_amount':w.total_amount.sum(),'extreme_return_count':int(w.extreme_return_count.sum()),'high_risk_signal_count':int(w.high_risk_signal_count.sum()),'impact_score':score,'impact_level':level,'event_interpretation':f"事件窗口内观察到市场波动与收益变化，可能关联于{e['event_name']}及同期其他因素，不构成确定因果。"})
 out=c['output_data_dir'];out.mkdir(exist_ok=True);import pandas as pd;pd.DataFrame(rows).to_csv(out/'event_window_analysis.csv',index=False,encoding='utf-8-sig');summary={'event_count':len(rows),'extreme_return_count':sum(x['extreme_return_count'] for x in rows),'generated_at':datetime.now().astimezone().isoformat(timespec='seconds')};(out/'event_impact_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8');c['platform_data_dir'].mkdir(exist_ok=True);(c['platform_data_dir']/'event_analysis.json').write_text(json.dumps({'summary':summary,'events':rows},ensure_ascii=False,default=str),encoding='utf8');c['reports_dir'].mkdir(exist_ok=True);(c['reports_dir']/'事件冲击分析报告.md').write_text('# 事件冲击分析报告\n\n基于事件日前后5个交易日窗口的市场表现进行观察；结果仅表示可能关联，不构成确定因果或投资建议。',encoding='utf8');print(json.dumps(summary,ensure_ascii=False));s.stop()
if __name__=='__main__':main()
