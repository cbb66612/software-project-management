from pyspark.sql import SparkSession


def main() -> None:
    spark = (
        SparkSession.builder
        .appName("AShare-Spark-Smoke-Test")
        .master("local[2]")
        .config("spark.sql.session.timeZone", "Asia/Shanghai")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    sample = spark.createDataFrame([(1, "Spark ready"), (2, "A-share project")], ["id", "message"])
    print(f"SPARK_VERSION={spark.version}")
    print(f"SMOKE_TEST_ROWS={sample.count()}")
    spark.stop()


if __name__ == "__main__":
    main()
