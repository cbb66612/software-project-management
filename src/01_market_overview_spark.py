"""Build reproducible all-market A-share summaries with local Apache Spark.

Input: one CSV per stock in the project root.
Output: UTF-8 CSV result tables under outputs/spark/.
"""

from pathlib import Path

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StringType, StructField, StructType


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "spark"

RAW_COLUMNS = [
    "交易所行情日期", "证券代码", "开盘价", "最高价", "最低价", "收盘价", "前收盘价",
    "成交量", "成交额", "复权状态", "换手率", "交易状态", "涨跌幅", "滚动市盈率",
    "市净率", "滚动市销率", "滚动市现率", "是否ST",
]


def write_csv(frame, name: str) -> None:
    (frame.coalesce(1).write.mode("overwrite").option("header", True)
     .option("encoding", "UTF-8").csv(str(OUTPUT / name)))


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    spark = (
        SparkSession.builder.appName("AShare-AllMarket-Overview")
        .master("local[4]")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.session.timeZone", "Asia/Shanghai")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    schema = StructType([StructField(col, StringType(), True) for col in RAW_COLUMNS])
    raw = (
        spark.read.option("header", True).option("encoding", "UTF-8")
        .schema(schema).csv(str(ROOT / "*.csv"))
    )
    market = raw.select(
        F.to_date("交易所行情日期", "yyyy-MM-dd").alias("trade_date"),
        F.col("证券代码").alias("stock_code"),
        *[F.col(col).cast("double").alias(alias) for col, alias in [
            ("开盘价", "open"), ("最高价", "high"), ("最低价", "low"),
            ("收盘价", "close"), ("前收盘价", "pre_close"), ("成交量", "volume"),
            ("成交额", "amount"), ("换手率", "turnover"), ("涨跌幅", "pct_change"),
            ("滚动市盈率", "pe_ttm"), ("市净率", "pb"), ("是否ST", "is_st"),
        ]],
    ).where(
        F.col("trade_date").isNotNull() & F.col("stock_code").isNotNull()
        & F.col("close").isNotNull() & (F.col("close") > 0)
    )

    overview = market.agg(
        F.count("*").alias("valid_records"),
        F.countDistinct("stock_code").alias("stocks"),
        F.min("trade_date").alias("first_trade_date"),
        F.max("trade_date").alias("last_trade_date"),
        F.countDistinct("trade_date").alias("trading_days"),
    )
    yearly = (market.withColumn("year", F.year("trade_date"))
        .groupBy("year")
        .agg(
            F.count("*").alias("records"),
            F.countDistinct("stock_code").alias("stocks"),
            F.countDistinct("trade_date").alias("trading_days"),
            F.avg("pct_change").alias("mean_daily_return_pct"),
            F.stddev_samp("pct_change").alias("daily_volatility_pct"),
            F.avg("turnover").alias("mean_turnover_pct"),
            F.sum("amount").alias("total_turnover_amount"),
        ).orderBy("year"))
    stock_risk = (market.groupBy("stock_code")
        .agg(
            F.count("*").alias("records"),
            F.min("trade_date").alias("first_date"),
            F.max("trade_date").alias("last_date"),
            F.avg("pct_change").alias("mean_daily_return_pct"),
            F.stddev_samp("pct_change").alias("daily_volatility_pct"),
            F.avg("turnover").alias("mean_turnover_pct"),
            F.sum("amount").alias("total_amount"),
        ).where(F.col("records") >= 200).orderBy(F.desc("daily_volatility_pct")))
    daily = (market.groupBy("trade_date")
        .agg(
            F.countDistinct("stock_code").alias("active_stocks"),
            F.avg("pct_change").alias("mean_return_pct"),
            F.stddev_samp("pct_change").alias("cross_section_volatility_pct"),
            F.sum("amount").alias("total_amount"),
            F.avg("turnover").alias("mean_turnover_pct"),
        ).orderBy("trade_date"))

    write_csv(overview, "00_overview")
    write_csv(yearly, "01_yearly_market")
    write_csv(stock_risk.limit(100), "02_top_100_volatility")
    write_csv(daily, "03_daily_market")

    row = overview.first().asDict()
    print("ALL_MARKET_SUMMARY=" + "; ".join(f"{key}={value}" for key, value in row.items()))
    spark.stop()


if __name__ == "__main__":
    main()
