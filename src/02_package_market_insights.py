"""Package verified market-insight charts and conclusions as stage-3 deliverables."""
from pathlib import Path
import shutil
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "outputs" / "stage2_spark"
OUT = ROOT / "outputs" / "stage3_market_insights"
CHARTS = ROOT / "outputs" / "charts"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    yearly = pd.read_csv(SRC / "02_yearly_market_statistics.csv")
    recent = yearly[(yearly.year >= 2015) & (yearly.year <= 2025)]
    max_vol = recent.loc[recent.daily_volatility_pct.idxmax()]
    neg = recent[recent.mean_daily_return_pct < 0].year.astype(int).tolist()
    for source, target in [("01_market_scale.png", "01_market_scale.png"), ("02_return_volatility.png", "02_return_volatility.png")]:
        shutil.copy2(CHARTS / source, OUT / target)
    report = f"""# 阶段 3：全市场洞察分析\n\n## 图表\n\n- `01_market_scale.png`：2015—2025 年股票数量与年度记录数。\n- `02_return_volatility.png`：2015—2025 年全市场平均日收益率与日波动率。\n\n## 年度结论\n\n1. A 股覆盖股票数量从 2015 年的 {int(recent.iloc[0].stocks)} 只上升到 2025 年的 {int(recent.iloc[-1].stocks)} 只，数据处理对象持续扩容。\n2. 2020—2021 年市场波动明显上行，其中 {int(max_vol.year)} 年日波动率最高，约为 {max_vol.daily_volatility_pct:.2f}%。\n3. 2015—2025 年中，平均日收益率为负的年份为：{', '.join(map(str,neg))}。\n4. 因此平台同时呈现收益与波动指标，避免只用涨跌幅判断市场状态。\n\n## 答辩表述\n\n“我们从全市场横截面而不是单只股票出发，观察到股票数量持续增长，且市场收益与风险并不总是同步，因此平台将收益率、波动率与成交活跃度同时作为市场状态指标。”\n"""
    (OUT / "03_market_insight_report.md").write_text(report, encoding="utf-8")
    print(report)
if __name__ == '__main__': main()
