"""市场统计与状态识别。运行：spark-submit scripts/03_market_stats.py"""
import json,math
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession,functions as F
ROOT=Path(__file__).resolve().parents[1]
def load_config():
 c=json.loads((ROOT/'config.json').read_text(encoding='utf8'))
 for k in ('cleaned_data_dir','output_data_dir','platform_data_dir','reports_dir'):
  p=Path(c[k]);c[k]=p if p.is_absolute() else ROOT/p
 return c
def create_spark():return SparkSession.builder.appName('AShare-Market-Stats').master('local[*]').config('spark.sql.session.timeZone','Asia/Shanghai').getOrCreate()
def load_cleaned_data(s,c):return s.read.parquet(str(c['cleaned_data_dir']/'stock_daily_cleaned.parquet'))
def build_yearly_stats(df):
 y=df.withColumn('year',F.year('trade_date')); base=y.groupBy('year').agg(F.countDistinct('stock_code').alias('stock_count'),F.count('*').alias('record_count'),F.countDistinct('trade_date').alias('trade_day_count'),F.avg('pct_change').alias('avg_daily_return'),F.stddev_samp('pct_change').alias('volatility'),F.avg('turnover_pct').alias('avg_turnover'),F.sum('amount').alias('total_amount'),F.sum(F.when(F.abs('pct_change')>30,1).otherwise(0)).alias('extreme_return_count'))
 sv=y.groupBy('year','stock_code').agg(F.stddev_samp('pct_change').alias('sv')); q=sv.groupBy('year').agg(F.expr('percentile_approx(sv,0.75)').alias('q')); hi=sv.join(q,'year').filter('sv>q').groupBy('year').count().withColumnRenamed('count','high_volatility_stock_count')
 return base.join(hi,'year','left').withColumn('annual_return_proxy',F.col('avg_daily_return')*F.col('trade_day_count')).orderBy('year')
def build_daily_stats(df):
 return df.groupBy('trade_date').agg(F.countDistinct('stock_code').alias('stock_count'),F.avg('pct_change').alias('avg_return'),F.expr('percentile_approx(pct_change,0.5)').alias('median_return'),F.sum(F.when(F.col('pct_change')>0,1).otherwise(0)).alias('up_stock_count'),F.sum(F.when(F.col('pct_change')<0,1).otherwise(0)).alias('down_stock_count'),F.sum(F.when(F.col('pct_change')==0,1).otherwise(0)).alias('flat_stock_count'),F.avg('turnover_pct').alias('avg_turnover'),F.sum('amount').alias('total_amount'),F.stddev_samp('pct_change').alias('volatility'),F.sum(F.when(F.abs('pct_change')>30,1).otherwise(0)).alias('extreme_return_count'),F.sum(F.when(F.abs('pct_change')>10,1).otherwise(0)).alias('high_volatility_count')).withColumn('up_ratio',F.col('up_stock_count')/F.col('stock_count')).orderBy('trade_date')
def classify_market_state(df,ret_field,vol_field,ret_threshold,vol_threshold):return df.withColumn('market_state',F.when((F.col(ret_field)>=F.lit(ret_threshold))&(F.col(vol_field)<F.lit(vol_threshold)), '稳健上涨').when(F.col(ret_field)>=F.lit(ret_threshold),'高波动上涨').when(F.col(vol_field)>=F.lit(vol_threshold),'高风险下跌').otherwise('低迷震荡'))
def build_frontend_json(y,d,summary):
 yl=[x.asDict(recursive=True) for x in y.collect()];dl=[x.asDict(recursive=True) for x in d.collect()]
 def clean(x):
  if isinstance(x,float) and not math.isfinite(x):return None
  if hasattr(x,'isoformat'):return x.isoformat()
  if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
  if isinstance(x,list):return [clean(v) for v in x]
  return x
 return clean({'summary':summary,'yearly':yl,'daily':dl,'market_state_by_year':[{'year':x['year'],'market_state':x['market_state']} for x in yl],'market_state_by_day':[{'trade_date':x['trade_date'],'market_state':x['market_state']} for x in dl],'charts':{'year_axis':[x['year'] for x in yl],'stock_count':[x['stock_count'] for x in yl],'annual_return':[x['annual_return_proxy'] for x in yl],'volatility':[x['volatility'] for x in yl],'daily_dates':[x['trade_date'] for x in dl],'daily_up_ratio':[x['up_ratio'] for x in dl],'daily_avg_return':[x['avg_return'] for x in dl],'daily_volatility':[x['volatility'] for x in dl]},'generated_at':summary['generated_at']})
def write_outputs(y,d,p,c):
 for x in (c['output_data_dir'],c['platform_data_dir'],c['reports_dir']):x.mkdir(parents=True,exist_ok=True)
 y.coalesce(1).write.mode('overwrite').option('header',True).csv(str(c['output_data_dir']/'_tmp_yearly'));d.coalesce(1).write.mode('overwrite').option('header',True).csv(str(c['output_data_dir']/'_tmp_daily'))
 # readable CSV exports
 y.toPandas().to_csv(c['output_data_dir']/'market_yearly_stats.csv',index=False,encoding='utf-8-sig');d.toPandas().to_csv(c['output_data_dir']/'market_daily_stats.csv',index=False,encoding='utf-8-sig');y.select('year','market_state').toPandas().to_csv(c['output_data_dir']/'market_state_by_year.csv',index=False,encoding='utf-8-sig');d.select('trade_date','market_state').toPandas().to_csv(c['output_data_dir']/'market_state_by_day.csv',index=False,encoding='utf-8-sig')
def main():
 c=load_config();s=create_spark();df=load_cleaned_data(s,c);y=build_yearly_stats(df);d=build_daily_stats(df);q=y.agg(F.expr('percentile_approx(avg_daily_return,0.5)').alias('r'),F.expr('percentile_approx(volatility,0.75)').alias('v')).first();y=classify_market_state(y,'avg_daily_return','volatility',q.r,q.v);qd=d.agg(F.expr('percentile_approx(avg_return,0.5)').alias('r'),F.expr('percentile_approx(volatility,0.75)').alias('v')).first();d=classify_market_state(d,'avg_return','volatility',qd.r,qd.v);cs=json.loads((c['output_data_dir']/'clean_summary.json').read_text());last=d.orderBy(F.desc('trade_date')).first();summary={**cs,'latest_trade_date':str(last.trade_date),'latest_market_state':last.market_state,'latest_up_ratio':last.up_ratio,'latest_avg_return':last.avg_return,'latest_volatility':last.volatility,'latest_total_amount':last.total_amount,'yearly_growth_summary':'年度股票覆盖与成交规模统计','generated_at':datetime.now().astimezone().isoformat(timespec='seconds')};write_outputs(y,d,None,c);data=build_frontend_json(y,d,summary);(c['output_data_dir']/'market_stats_summary.json').write_text(json.dumps(data['summary'],ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8');(c['platform_data_dir']/'market_stats.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8');(c['reports_dir']/'市场统计与状态识别报告.md').write_text('# 市场统计与状态识别报告\n\n基于正式清洗数据池，收益高于中位数且波动低于75分位数为稳健上涨；收益高且波动高为高波动上涨；收益低且波动高为高风险下跌，其余为低迷震荡。后续风险画像使用安全池，事件分析解释极端波动。仅用于课程实验，不构成投资建议。',encoding='utf8');print(json.dumps(summary,ensure_ascii=False));s.stop()
if __name__=='__main__':main()
