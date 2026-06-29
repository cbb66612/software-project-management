"""Build stage-4 risk monitoring deliverables from Spark volatility results."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'outputs'/'stage2_spark'/'03_top100_volatility_stocks.csv'
OUT=ROOT/'outputs'/'stage4_risk_monitoring'

def level(v):
    if v >= 50: return '高风险'
    if v >= 20: return '中风险'
    return '关注'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(SRC)
    df['risk_level']=df['daily_volatility_pct'].map(level)
    df['risk_score']=(df['daily_volatility_pct']/df['daily_volatility_pct'].max()*100).round(1)
    top=df[['stock_code','daily_volatility_pct','mean_turnover_pct','records','risk_level','risk_score']].head(20)
    top.to_csv(OUT/'01_top20_risk_watchlist.csv',index=False,encoding='utf-8-sig')
    payload=top.to_dict(orient='records')
    (OUT/'02_risk_watchlist.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    report='''# 阶段 4：风险监测模块\n\n## 指标定义\n\n- 日波动率：个股每日涨跌幅的样本标准差，数值越高表示历史价格波动越剧烈。\n- 平均换手率：衡量交易活跃程度，结合波动率用于辅助识别高风险标的。\n- 风险等级：日波动率 ≥50% 为高风险；20%—50% 为中风险；低于20% 为关注。\n- 风险分数：将 Top100 股票日波动率归一化至 0—100，用于平台排序展示。\n\n## 使用边界\n\n风险名单仅基于历史行情统计，不构成买卖建议。它用于帮助用户快速定位需要进一步研究的高波动标的。\n'''
    (OUT/'03_risk_indicator_spec.md').write_text(report,encoding='utf-8')
    print(f'RISK_READY: {len(top)} stocks; high risk={sum(top.risk_level=="高风险")}')
if __name__=='__main__':main()
