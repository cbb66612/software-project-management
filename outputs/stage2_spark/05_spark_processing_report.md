# 阶段 2：Spark 全市场处理报告

## 处理任务

- 运行脚本：`src/01_market_overview_spark.py`
- 执行框架：Apache Spark 3.5.8，本地 `local[4]` 并行模式。
- 读取范围：项目根目录全部股票 CSV。
- 清洗规则：日期、代码、收盘价不能为空；收盘价必须大于 0；行情字段转换为 double。

## 处理成果

全市场概览：`17689108,5477,1990-12-19,2026-03-10,8596`

已输出四类表：全市场概览、年度统计、Top100 高波动股票、日度市场统计。

## 可复现运行

```powershell
# 配置 Spark/Hadoop 后执行
spark-submit src/01_market_overview_spark.py
```
