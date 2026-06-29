from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"


def spark_part(folder: Path) -> Path:
    return next(folder.glob("part-*.csv"))


def style() -> None:
    plt.rcParams.update({
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial"],
        "axes.unicode_minus": False,
        "figure.dpi": 160,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    style()
    yearly = pd.read_csv(spark_part(ROOT / "outputs" / "spark" / "01_yearly_market"))
    yearly = yearly.query("2015 <= year <= 2025")
    metrics = pd.read_csv(ROOT / "outputs" / "spark_model_v3" / "00_model_metrics.csv")
    pred = pd.read_csv(spark_part(ROOT / "outputs" / "spark_model_v3" / "01_predictions"))
    pred["trade_date"] = pd.to_datetime(pred["trade_date"])

    fig, ax1 = plt.subplots(figsize=(9.6, 5.2))
    ax1.plot(yearly["year"], yearly["stocks"], marker="o", linewidth=2.8, color="#1668dc")
    ax1.set_ylabel("上市股票数（只）", color="#1668dc")
    ax1.set_xlabel("年份")
    ax1.grid(axis="y", alpha=0.22)
    ax2 = ax1.twinx()
    ax2.bar(yearly["year"], yearly["records"] / 1e6, color="#8ec5ff", alpha=0.7, width=0.62)
    ax2.set_ylabel("年度记录数（百万条）", color="#4b88c9")
    ax1.set_title("A股数据规模持续增长（2015—2025）", fontsize=17, fontweight="bold")
    save(fig, "01_market_scale.png")

    fig, ax = plt.subplots(figsize=(9.6, 5.2))
    colors = ["#d94b4b" if x < 0 else "#2da47a" for x in yearly["mean_daily_return_pct"]]
    ax.bar(yearly["year"], yearly["mean_daily_return_pct"], color=colors, width=0.62, label="平均日收益率（%）")
    ax2 = ax.twinx()
    ax2.plot(yearly["year"], yearly["daily_volatility_pct"], color="#f0a21b", marker="o", linewidth=2.5, label="日波动率（%）")
    ax.axhline(0, color="#8b8b8b", linewidth=0.8)
    ax.set_xlabel("年份")
    ax.set_ylabel("平均日收益率（%）")
    ax2.set_ylabel("日波动率（%）")
    ax.set_title("全市场收益与波动特征（2015—2025）", fontsize=17, fontweight="bold")
    ax.grid(axis="y", alpha=0.2)
    save(fig, "02_return_volatility.png")

    tail = pred.groupby("model", group_keys=False).tail(120)
    actual = tail[tail["model"] == "linear_regression"]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.plot(actual["trade_date"], actual["target_next_close"], color="#202020", linewidth=2.4, label="真实次日收盘价")
    palette = {"linear_regression": "#1668dc", "random_forest": "#ee7b30"}
    labels = {"linear_regression": "线性回归预测", "random_forest": "随机森林预测"}
    for model, group in tail.groupby("model"):
        ax.plot(group["trade_date"], group["prediction"], color=palette[model], linewidth=1.8, alpha=0.9, label=labels[model])
    ax.set_title("浦发银行：测试集真实价格与模型预测", fontsize=17, fontweight="bold")
    ax.set_ylabel("收盘价（元）")
    ax.set_xlabel("交易日")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    save(fig, "03_prediction_backtest.png")

    plot = metrics.set_index("model").loc[["linear_regression", "random_forest"]]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.5))
    friendly = ["线性回归", "随机森林"]
    axes[0].bar(friendly, plot["mae"], color=["#1668dc", "#ee7b30"], width=0.55)
    axes[0].set_title("MAE（越低越好）", fontweight="bold")
    axes[0].set_ylabel("误差（元）")
    axes[1].bar(friendly, plot["rmse"], color=["#1668dc", "#ee7b30"], width=0.55)
    axes[1].set_title("RMSE（越低越好）", fontweight="bold")
    axes[1].set_ylabel("误差（元）")
    for axis in axes:
        axis.grid(axis="y", alpha=0.2)
    save(fig, "04_model_metrics.png")


if __name__ == "__main__":
    main()
