"""Create a shared time-ordered dataset for LR, ARIMA and Random Forest."""
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'/'stage5_model_dataset'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    raw=pd.read_csv(ROOT/'sh.600000.csv')
    raw['trade_date']=pd.to_datetime(raw['交易所行情日期'])
    cols={'收盘价':'close','成交量':'volume','成交额':'amount','换手率':'turnover','涨跌幅':'pct_change'}
    df=raw.rename(columns=cols)[['trade_date',*cols.values()]].copy()
    df=df[df.trade_date>='2015-01-01'].sort_values('trade_date')
    for c in cols.values(): df[c]=pd.to_numeric(df[c],errors='coerce')
    df['lag_close_1']=df.close.shift(1);df['lag_close_5']=df.close.shift(5);df['ma5']=df.close.rolling(5).mean();df['target_next_close']=df.close.shift(-1)
    df=df.dropna().reset_index(drop=True)
    cut=int(len(df)*.8);train,test=df.iloc[:cut].copy(),df.iloc[cut:].copy()
    train.to_csv(OUT/'01_train_set.csv',index=False,encoding='utf-8-sig');test.to_csv(OUT/'02_test_set.csv',index=False,encoding='utf-8-sig')
    feature_spec='''# 三模型统一实验设计\n\n- 标的：浦发银行（sh.600000）\n- 时间范围：2015-01-01 至 2026-03-10\n- 预测目标：下一交易日收盘价 `target_next_close`\n- 划分方式：按时间顺序，前 80% 为训练集，后 20% 为测试集。\n- 特征（线性回归、随机森林）：当日收盘价、1/5 日滞后收盘价、5 日均线、成交量、成交额、换手率、涨跌幅。\n- ARIMA 输入：同一训练区间的收盘价序列；预测同一测试区间。\n- 公共评估指标：MAE、RMSE、R²。\n'''
    (OUT/'03_experiment_protocol.md').write_text(feature_spec,encoding='utf-8')
    pd.DataFrame([{'total_rows':len(df),'train_rows':len(train),'test_rows':len(test),'train_start':train.trade_date.iloc[0].date(),'train_end':train.trade_date.iloc[-1].date(),'test_start':test.trade_date.iloc[0].date(),'test_end':test.trade_date.iloc[-1].date()}]).to_csv(OUT/'04_split_summary.csv',index=False,encoding='utf-8-sig')
    print(f'DATASET_READY total={len(df)} train={len(train)} test={len(test)}')
if __name__=='__main__':main()
