"""Spark 标准化清洗：python scripts/01_clean_spark.py 或 spark-submit scripts/01_clean_spark.py。"""
from __future__ import annotations
import argparse,json,logging,re,traceback
from datetime import datetime
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

ROOT=Path(__file__).resolve().parents[1]; PAT=re.compile(r'^(sh|sz)\.\d{6}\.csv$',re.I)
C={'trade_date':('交易所行情日期','日期','date','trade_date'),'stock_code':('证券代码','股票代码','code','stock_code'),'open':('开盘价','open'),'high':('最高价','high'),'low':('最低价','low'),'close':('收盘价','close'),'volume':('成交量','volume'),'amount':('成交额','amount'),'turnover_pct':('换手率','turnover','turnover_pct'),'pct_change':('涨跌幅','pct_chg','pct_change'),'is_st':('是否ST','ST标识','is_st')}

def load_config():
    c=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
    for k in ('raw_data_dir','cleaned_data_dir','audit_data_dir','output_data_dir','platform_data_dir','reports_dir'):
        p=Path(c[k]);c['_'+k]=p if p.is_absolute() else ROOT/p
    if c.get('raw_data_mode')!='root_csv':raise ValueError('仅支持 raw_data_mode=root_csv')
    return c
def create_spark(log_level='INFO'):
    try:
        spark=SparkSession.builder.appName('AShare-Standardized-Cleaning').master('local[*]').config('spark.sql.session.timeZone','Asia/Shanghai').getOrCreate();spark.sparkContext.setLogLevel(log_level.upper());return spark
    except Exception as e:raise RuntimeError('本地 Spark 不可用。请安装 Java 与 PySpark，并使用 spark-submit 运行。') from e
def find_raw_csv_files(c):return sorted(str(p) for p in c['_raw_data_dir'].iterdir() if p.is_file() and PAT.fullmatch(p.name))
def standardize_columns(df):
    lookup={x.strip().lstrip('\ufeff').casefold():x for x in df.columns}; out=[]
    for target,candidates in C.items():
        source=next((lookup[x.casefold()] for x in candidates if x.casefold() in lookup),None)
        if target=='trade_date':out.append(F.to_date(F.col(source)).alias(target) if source else F.lit(None).cast('date').alias(target))
        elif target in ('stock_code','is_st'):out.append(F.trim(F.col(source).cast('string')).alias(target) if source else F.lit(None).cast('string').alias(target))
        else:out.append(F.col(source).cast('double').alias(target) if source else F.lit(None).cast('double').alias(target))
    return df.select(*out)
def add_quality_flags(df):
    missing=F.col('trade_date').isNull()|F.col('stock_code').isNull()|(F.length('stock_code')==0)
    invalid_date=F.col('trade_date').isNull(); invalid_close=F.col('close').isNull()|(F.col('close')<=0)
    invalid_ohlc=(F.col('open')<=0)|(F.col('high')<=0)|(F.col('low')<=0)|(F.col('close')<=0)
    logic=(F.col('high')<F.col('low'))|(F.col('close')<F.col('low'))|(F.col('close')>F.col('high'))
    return df.withColumn('is_missing_key',missing).withColumn('is_invalid_date',invalid_date).withColumn('is_invalid_close',invalid_close).withColumn('is_invalid_ohlc',invalid_ohlc).withColumn('is_price_logic_error',logic).withColumn('is_extreme_return',F.abs('pct_change')>30)
def build_model_safe_pool(df):
    # 排除指数代码（如 sh.000xxx、sz.399xxx），仅保留常见 A 股股票代码段。
    equity=F.col('stock_code').rlike(r'^(sh\.(60|601|603|605|688)|sz\.(00[0123]|002|003|30[012]))')
    base=df.filter(~F.col('is_missing_key')&~F.col('is_invalid_date')&~F.col('is_invalid_close')&~F.col('is_invalid_ohlc')&~F.col('is_price_logic_error')&~F.col('is_extreme_return')&(F.col('trade_date')>=F.lit('2015-01-01'))&equity)
    eligible=base.groupBy('stock_code').count().filter('count >= 200').select('stock_code')
    return base.join(eligible,'stock_code','inner').withColumn('is_safe_for_model',F.lit(True))
def write_outputs(standardized,cleaned,safe,invalid,extreme,c,smoke):
    for p in (c['_cleaned_data_dir'],c['_audit_data_dir']):p.mkdir(parents=True,exist_ok=True)
    pre='_smoke_' if smoke else ''
    for df,name in ((standardized,'stock_daily_standardized.parquet'),(cleaned,'stock_daily_cleaned.parquet'),(safe,'stock_daily_model_safe.parquet')):df.write.mode('overwrite').parquet(str(c['_cleaned_data_dir']/(pre+name)))
    invalid.write.mode('overwrite').parquet(str(c['_audit_data_dir']/(pre+'spark_invalid_records.parquet')));extreme.write.mode('overwrite').parquet(str(c['_audit_data_dir']/(pre+'spark_extreme_return_records.parquet')))
def build_summary(standardized,cleaned,safe,invalid,extreme,file_count):
    a=standardized.agg(F.count('*').alias('n'),F.min('trade_date').alias('start'),F.max('trade_date').alias('end'),F.countDistinct('stock_code').alias('stocks')).first()
    return {'raw_file_count':file_count,'raw_total_records':a['n'],'standardized_records':a['n'],'cleaned_records':cleaned.count(),'model_safe_records':safe.count(),'invalid_record_count':invalid.count(),'extreme_return_count':extreme.count(),'start_date':str(a['start']) if a['start'] else None,'end_date':str(a['end']) if a['end'] else None,'stock_count':a['stocks'],'model_safe_stock_count':safe.select('stock_code').distinct().count(),'generated_at':datetime.now().astimezone().isoformat(timespec='seconds')}
def parse_args():
    p=argparse.ArgumentParser();p.add_argument('--smoke-test',action='store_true');p.add_argument('--limit-files',type=int,default=5);p.add_argument('--log-level',default='INFO');return p.parse_args()
def main():
    args=parse_args();logging.basicConfig(level=getattr(logging,args.log_level.upper(),logging.INFO),format='%(asctime)s %(levelname)s %(message)s');log=logging.getLogger('clean')
    c=load_config(); all_files=find_raw_csv_files(c); files=all_files[:args.limit_files] if args.smoke_test else all_files
    log.info('project_root=%s raw_data_dir=%s found_csv=%s selected_csv=%s smoke_test=%s',ROOT,c['_raw_data_dir'],len(all_files),len(files),args.smoke_test)
    if args.smoke_test: log.info('smoke_files=%s',files)
    sp=create_spark(args.log_level)
    try:
        log.info('reading CSV'); raw=sp.read.option('header',True).option('encoding','UTF-8').csv(files);log.info('raw_schema=%s',raw.schema.simpleString()); standard=add_quality_flags(standardize_columns(raw)).cache();log.info('standardized_columns=%s',standard.columns);log.info('quality_flags=%s',[x for x in standard.columns if x.startswith('is_')])
        cleaned=standard.filter(~F.col('is_missing_key')&~F.col('is_invalid_date')&~F.col('is_invalid_close')&~F.col('is_invalid_ohlc')&~F.col('is_price_logic_error')).cache()
        safe=build_model_safe_pool(standard).cache(); invalid=standard.filter(F.col('is_missing_key')|F.col('is_invalid_date')|F.col('is_invalid_close')|F.col('is_invalid_ohlc')|F.col('is_price_logic_error')); extreme=standard.filter('is_extreme_return')
        write_outputs(standard,cleaned,safe,invalid,extreme,c,args.smoke_test); s=build_summary(standard,cleaned,safe,invalid,extreme,len(files));log.info('summary standardized_records=%s cleaned_records=%s model_safe_records=%s invalid_record_count=%s extreme_return_count=%s',s['standardized_records'],s['cleaned_records'],s['model_safe_records'],s['invalid_record_count'],s['extreme_return_count'])
        for p in (c['_output_data_dir'],c['_platform_data_dir'],c['_reports_dir']):p.mkdir(parents=True,exist_ok=True)
        pre='_smoke_' if args.smoke_test else ''
        (c['_output_data_dir']/(pre+'clean_summary.json')).write_text(json.dumps(s,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
        if not args.smoke_test:(c['_platform_data_dir']/'clean_summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
        (c['_reports_dir']/(pre+'Spark清洗报告.md')).write_text(f'''# Spark清洗报告\n\n输入根目录 {s['raw_file_count']} 个原始 CSV、{s['raw_total_records']} 条记录。脚本将中文字段标准化为 trade_date、stock_code、OHLC、成交与收益字段，并附加质量标记。\n\n清洗数据池剔除缺失键、无效日期/价格、OHLC 非法与价格逻辑错误；极端收益不删除，保留标记和独立 Parquet，供事件冲击分析解释。建模安全池还要求非极端收益、2015 年后、股票代码而非指数、单股至少 200 个交易日。\n\n后续市场统计使用 cleaned，风险画像/模型训练使用 model_safe，事件分析使用 extreme 样本与保留的完整标准化数据。仅用于课程实验，不构成投资建议。\n''',encoding='utf-8')
        print('清洗完成：',json.dumps(s,ensure_ascii=False))
    finally:sp.stop()
if __name__=='__main__':
    try:main()
    except Exception:
        logging.exception('Spark 清洗失败，完整 traceback 如下');traceback.print_exc();raise
