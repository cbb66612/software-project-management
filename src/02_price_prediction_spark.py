"""Time-ordered Spark ML backtest for the existing PuFa Bank case study."""

import csv
from pathlib import Path

from pyspark.ml import Pipeline
from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import LinearRegression, RandomForestRegressor
from pyspark.sql import SparkSession, Window, functions as F


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "spark_model_v3"
SOURCE = ROOT / "sh.600000.csv"


def write_csv(frame, name: str) -> None:
    (frame.coalesce(1).write.mode("overwrite").option("header", True)
     .option("encoding", "UTF-8").csv(str(OUT / name)))


def write_metrics(rows) -> None:
    with (OUT / "00_model_metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["model", "mae", "rmse", "r2", "train_rows", "test_rows"])
        writer.writerows(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    spark = (
        SparkSession.builder.appName("AShare-Price-Prediction-Backtest")
        .master("local[2]").config("spark.sql.session.timeZone", "Asia/Shanghai")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    raw = spark.read.option("header", True).csv(str(SOURCE))
    data = raw.select(
        F.to_date("交易所行情日期", "yyyy-MM-dd").alias("trade_date"),
        F.col("收盘价").cast("double").alias("close"),
        F.col("成交量").cast("double").alias("volume"),
        F.col("成交额").cast("double").alias("amount"),
        F.col("换手率").cast("double").alias("turnover"),
        F.col("涨跌幅").cast("double").alias("pct_change"),
    ).where(F.col("trade_date") >= F.lit("2015-01-01"))

    order = Window.orderBy("trade_date")
    ma5 = Window.orderBy("trade_date").rowsBetween(-4, 0)
    featured = (data
        .withColumn("lag_close_1", F.lag("close", 1).over(order))
        .withColumn("lag_close_5", F.lag("close", 5).over(order))
        .withColumn("ma5", F.avg("close").over(ma5))
        .withColumn("target_next_close", F.lead("close", 1).over(order))
        .withColumn("sequence", F.row_number().over(order))
        .dropna())

    split_at = featured.agg(F.expr("percentile_approx(sequence, 0.8)").alias("cutoff")).first()["cutoff"]
    train = featured.where(F.col("sequence") <= split_at)
    test = featured.where(F.col("sequence") > split_at)
    features = ["close", "lag_close_1", "lag_close_5", "ma5", "volume", "amount", "turnover", "pct_change"]
    assembler = VectorAssembler(inputCols=features, outputCol="features")
    evaluators = {
        "mae": RegressionEvaluator(labelCol="target_next_close", predictionCol="prediction", metricName="mae"),
        "rmse": RegressionEvaluator(labelCol="target_next_close", predictionCol="prediction", metricName="rmse"),
        "r2": RegressionEvaluator(labelCol="target_next_close", predictionCol="prediction", metricName="r2"),
    }
    models = {
        "linear_regression": LinearRegression(featuresCol="features", labelCol="target_next_close", maxIter=100),
        "random_forest": RandomForestRegressor(featuresCol="features", labelCol="target_next_close", numTrees=80, maxDepth=8, seed=42),
    }
    metric_rows, prediction_frames = [], []
    for name, estimator in models.items():
        pipeline = Pipeline(stages=[assembler, estimator])
        model = pipeline.fit(train)
        pred = model.transform(test).select("trade_date", "close", "target_next_close", "prediction")
        metric_rows.append((name, float(evaluators["mae"].evaluate(pred)), float(evaluators["rmse"].evaluate(pred)), float(evaluators["r2"].evaluate(pred)), int(train.count()), int(test.count())))
        prediction_frames.append(pred.withColumn("model", F.lit(name)))

    predictions = prediction_frames[0].unionByName(prediction_frames[1]).orderBy("model", "trade_date")
    write_metrics(metric_rows)
    write_csv(predictions, "01_predictions")
    print("MODEL_METRICS")
    for row in sorted(metric_rows, key=lambda item: item[2]):
        print(row)
    spark.stop()


if __name__ == "__main__":
    main()
