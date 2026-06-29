import json,math
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession,functions as F,Window
ROOT=Path(__file__).resolve().parents[1]
def load_config():
 c=json.loads((ROOT/'config.json').read_text(encoding='utf8'))
 for k in ('cleaned_data_dir','output_data_dir','platform_data_dir','reports_dir'):
  p=Path(c[k]);c[k]=p if p.is_absolute() else ROOT/p
 return c
def create_spark():return SparkSession.builder.appName('AShare-Risk-Profile').master('local[*]').getOrCreate()
def load_data(s,c):return s.read.parquet(str(c['cleaned_data_dir']/'stock_daily_model_safe.parquet'))
def main():
 c=load_config();s=create_spark();df=load_data(s,c);w=Window.partitionBy('stock_code').orderBy('trade_date').rowsBetween(Window.unboundedPreceding,0);x=df.withColumn('peak',F.max('close').over(w)).withColumn('drawdown',(F.col('close')/F.col('peak')-1)*100)
 p=x.groupBy('stock_code').agg(F.count('*').alias('trade_day_count'),F.avg('pct_change').alias('avg_return'),F.stddev_samp('pct_change').alias('volatility'),F.min('drawdown').alias('max_drawdown'),F.avg('turnover_pct').alias('avg_turnover'),F.avg('amount').alias('avg_amount'),F.sum(F.when(F.abs('pct_change')>30,1).otherwise(0)).alias('extreme_return_count'))
 q=p.agg(F.expr('percentile_approx(volatility,0.95)').alias('v95'),F.expr('percentile_approx(avg_turnover,0.95)').alias('t95'),F.expr('percentile_approx(abs(max_drawdown),0.95)').alias('d95')).first();p=p.withColumn('risk_score',F.least(F.lit(100.0),F.round(100*(.5*F.col('volatility')/q.v95+.3*F.abs('max_drawdown')/q.d95+.2*F.col('avg_turnover')/q.t95),1))).withColumn('risk_level',F.when(F.col('risk_score')>=80,'极高风险').when(F.col('risk_score')>=60,'高风险').when(F.col('risk_score')>=35,'中风险').otherwise('低风险')).withColumn('risk_type',F.when(F.col('extreme_return_count')>0,'异常风险型').when(F.col('volatility')>=q.v95,'高波动型').when(F.col('avg_turnover')>=q.t95,'活跃交易型').when(F.col('max_drawdown')<=-30,'趋势不稳定型').otherwise('稳健型')).orderBy(F.desc('risk_score'))
 out=c['output_data_dir'];out.mkdir(exist_ok=True);pdf=p.toPandas();pdf.to_csv(out/'risk_profile.csv',index=False,encoding='utf-8-sig');pdf.head(100).to_csv(out/'risk_rank_top100.csv',index=False,encoding='utf-8-sig');summary={'stock_count':len(pdf),'high_risk_count':int((pdf.risk_level=='高风险').sum()),'extreme_high_risk_count':int((pdf.risk_level=='极高风险').sum()),'generated_at':datetime.now().astimezone().isoformat(timespec='seconds')};(out/'risk_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8');c['platform_data_dir'].mkdir(exist_ok=True);(c['platform_data_dir']/'risk_profile.json').write_text(json.dumps({'summary':summary,'top100':pdf.head(100).replace({float('nan'):None}).to_dict('records')},ensure_ascii=False,default=str),encoding='utf8');c['reports_dir'].mkdir(exist_ok=True);(c['reports_dir']/'个股风险画像报告.md').write_text('# 个股风险画像报告\n\n基于建模安全数据池，综合波动率、最大回撤和换手率形成0–100风险分数。仅用于课程实验，不构成投资建议。',encoding='utf8');print(json.dumps(summary,ensure_ascii=False));s.stop()
if __name__=='__main__':main()
