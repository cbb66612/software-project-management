"""Package completed Spark outputs as stage-2 deliverables."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "outputs" / "spark"
OUT = ROOT / "outputs" / "stage2_spark"

def source_part(name):
    return next((SRC / name).glob("part-*.csv"))

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = {
        "01_market_overview.csv": "00_overview",
        "02_yearly_market_statistics.csv": "01_yearly_market",
        "03_top100_volatility_stocks.csv": "02_top_100_volatility",
        "04_daily_market_statistics.csv": "03_daily_market",
    }
    for target, source in mapping.items():
        shutil.copy2(source_part(source), OUT / target)
    overview = (OUT / "01_market_overview.csv").read_text(encoding="utf-8").splitlines()[1]
    report = f"""# 阶段 2：Spark 全市场处理报告\n\n## 处理任务\n\n- 运行脚本：`src/01_market_overview_spark.py`\n- 执行框架：Apache Spark 3.5.8，本地 `local[4]` 并行模式。\n- 读取范围：项目根目录全部股票 CSV。\n- 清洗规则：日期、代码、收盘价不能为空；收盘价必须大于 0；行情字段转换为 double。\n\n## 处理成果\n\n全市场概览：`{overview}`\n\n已输出四类表：全市场概览、年度统计、Top100 高波动股票、日度市场统计。\n\n## 可复现运行\n\n```powershell\n# 配置 Spark/Hadoop 后执行\nspark-submit src/01_market_overview_spark.py\n```\n"""
    (OUT / "05_spark_processing_report.md").write_text(report, encoding="utf-8")
    print("STAGE2_READY", OUT)

if __name__ == "__main__": main()
