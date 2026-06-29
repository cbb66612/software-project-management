"""Stage A: audit raw universe and build the analysis-safe stock pool."""
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, Window
from pyspark.sql.types import StructType,StructField,StringType

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'/'audit_rebuild'
COLS=['交易所行情日期','证券代码','开盘价','最高价','最低价','收盘价','前收盘价','成交量','成交额','复权状态','换手率','交易状态','涨跌幅','滚动市盈率','市净率','滚动市销率','滚动市现率','是否ST']
def write(df,name): df.coalesce(1).write.mode('overwrite').option('header',True).csv(str(OUT/name))
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 spark=SparkSession.builder.appName('AShare-Universe-Audit').master('local[4]').config('spark.sql.session.timeZone','Asia/Shanghai').getOrCreate();spark.sparkContext.setLogLevel('WARN')
 schema=StructType([StructField(x,StringType(),True) for x in COLS]);raw=spark.read.option('header',True).schema(schema).csv(str(ROOT/'*.csv'))
 clean=raw.select(F.to_date('交易所行情日期').alias('trade_date'),F.col('证券代码').alias('code'),F.col('收盘价').cast('double').alias('close'),F.col('涨跌幅').cast('double').alias('pct_change'),F.col('换手率').cast('double').alias('turnover'))
 typed=clean.withColumn('asset_type',F.when(F.col('code').startswith('sz.399'),'index').otherwise('stock'))
 write(typed.groupBy('asset_type').agg(F.count('*').alias('records'),F.countDistinct('code').alias('codes'),F.min('trade_date').alias('first_date'),F.max('trade_date').alias('last_date')),'01_universe_split')
 write(typed.agg(F.count('*').alias('raw_records'),F.sum(F.when(F.col('trade_date').isNull(),1).otherwise(0)).alias('missing_date'),F.sum(F.when(F.col('code').isNull(),1).otherwise(0)).alias('missing_code'),F.sum(F.when(F.col('close').isNull()|(F.col('close')<=0),1).otherwise(0)).alias('invalid_close'),F.sum(F.when(F.abs(F.col('pct_change'))>30,1).otherwise(0)).alias('extreme_return_over_30pct')),'02_quality_audit')
 dup=typed.groupBy('code','trade_date').count().where('count>1').agg(F.sum('count').alias('duplicate_rows'),F.count('*').alias('duplicate_keys'));write(dup,'03_duplicate_audit')
 outliers=typed.where((F.col('asset_type')=='stock')&(F.abs(F.col('pct_change'))>30)).select('code','trade_date','pct_change','close','turnover').orderBy(F.desc(F.abs('pct_change')));write(outliers,'04_extreme_return_samples')
 # Analysis-safe pool: actual equities only, valid close, and near-modern market period for comparable risk statistics.
 safe=typed.where((F.col('asset_type')=='stock')&F.col('trade_date').isNotNull()&(F.col('close')>0)).dropDuplicates(['code','trade_date'])
 safe.where(F.col('trade_date')>='2015-01-01').write.mode('overwrite').parquet(str(OUT/'analysis_stock_pool_2015plus'))
 write(safe.agg(F.count('*').alias('safe_stock_records'),F.countDistinct('code').alias('safe_stock_codes'),F.min('trade_date').alias('first_date'),F.max('trade_date').alias('last_date')),'05_safe_pool_summary')
 spark.stop()
if __name__=='__main__':main()
