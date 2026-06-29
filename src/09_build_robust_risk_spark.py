"""Build an audit-safe risk ranking from 2015+ equities with capped abnormal returns."""
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

ROOT=Path(__file__).resolve().parents[1];IN=ROOT/'outputs'/'audit_rebuild'/'analysis_stock_pool_2015plus';OUT=ROOT/'outputs'/'risk_rebuild'
def main():
 OUT.mkdir(parents=True,exist_ok=True);sp=SparkSession.builder.appName('Robust-Risk').master('local[4]').getOrCreate();sp.sparkContext.setLogLevel('WARN')
 df=sp.read.parquet(str(IN)).where(F.abs('pct_change')<=30).where(F.col('pct_change').isNotNull())
 metrics=df.groupBy('code').agg(F.count('*').alias('records'),F.stddev_samp('pct_change').alias('daily_volatility_pct'),F.avg('turnover').alias('mean_turnover_pct'),F.expr('percentile_approx(abs(pct_change),0.95)').alias('p95_abs_return_pct')).where('records>=200')
 q=metrics.approxQuantile('daily_volatility_pct',[.5,.8,.95],0.001);p50,p80,p95=q
 ranked=metrics.withColumn('risk_level',F.when(F.col('daily_volatility_pct')>=p95,'高风险').when(F.col('daily_volatility_pct')>=p80,'中风险').otherwise('关注')).withColumn('risk_score',F.least(F.lit(100.0),F.round(F.col('daily_volatility_pct')/F.lit(p95)*100,1))).orderBy(F.desc('daily_volatility_pct'))
 ranked.limit(30).coalesce(1).write.mode('overwrite').option('header',True).csv(str(OUT/'01_robust_risk_top30'))
 sp.createDataFrame([(p50,p80,p95)],['p50_volatility','p80_volatility','p95_volatility']).coalesce(1).write.mode('overwrite').option('header',True).csv(str(OUT/'02_risk_thresholds'))
 sp.stop()
if __name__=='__main__':main()
