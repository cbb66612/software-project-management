"""只读盘点项目根目录的 A 股原始 CSV。

运行方式：
    python scripts/00_inventory.py

脚本依据项目根目录的 config.json 定位原始数据。它不会移动、修改或删除
任何 CSV；仅在 data/audit、data/output、platform/data 和 reports 下生成盘点产物。
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config.json"
FILE_PATTERN = re.compile(r"^(?P<market_prefix>sh|sz)\.(?P<code>\d{6})\.csv$", re.IGNORECASE)
# 数据源的实际字段为“交易所行情日期”，同时保留常见中英文别名。
DATE_CANDIDATES = ("日期", "交易所行情日期", "date", "trade_date", "日期时间")
CODE_CANDIDATES = ("股票代码", "证券代码", "code", "stock_code", "ts_code")
ENCODINGS = ("utf-8-sig", "utf-8", "gb18030")
CHUNK_SIZE = 100_000


def load_config() -> dict[str, Any]:
    """读取并校验项目配置，解析相对路径。"""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"未找到配置文件：{CONFIG_PATH}")
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        config = json.load(handle)

    required = {
        "raw_data_mode",
        "raw_data_dir",
        "audit_data_dir",
        "output_data_dir",
        "platform_data_dir",
        "reports_dir",
    }
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"config.json 缺少字段：{', '.join(missing)}")
    if config["raw_data_mode"] != "root_csv":
        raise ValueError("当前盘点脚本仅支持 raw_data_mode = root_csv")

    for key in ("raw_data_dir", "audit_data_dir", "output_data_dir", "platform_data_dir", "reports_dir"):
        path = Path(config[key])
        config[f"_{key}_path"] = path if path.is_absolute() else ROOT / path
    return config


def find_raw_csv_files(config: dict[str, Any]) -> list[Path]:
    """仅枚举 raw_data_dir 的第一层 sh./sz. 原始行情 CSV。"""
    raw_dir = config["_raw_data_dir_path"]
    if not raw_dir.is_dir():
        raise NotADirectoryError(f"原始数据目录不存在：{raw_dir}")
    return sorted(
        (path for path in raw_dir.iterdir() if path.is_file() and FILE_PATTERN.fullmatch(path.name)),
        key=lambda path: path.name,
    )


def _normalise_column_name(name: Any) -> str:
    return str(name).strip().lstrip("\ufeff").casefold()


def _find_column(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    lookup = {_normalise_column_name(column): column for column in columns}
    for candidate in candidates:
        match = lookup.get(_normalise_column_name(candidate))
        if match is not None:
            return match
    return None


def _read_header(path: Path) -> tuple[list[str], str]:
    """按常见中文 CSV 编码读取表头。"""
    errors: list[str] = []
    for encoding in ENCODINGS:
        try:
            frame = pd.read_csv(path, nrows=0, encoding=encoding)
            return [str(column) for column in frame.columns], encoding
        except Exception as exc:  # 保留多编码失败信息以便审计
            errors.append(f"{encoding}: {type(exc).__name__}: {exc}")
    raise ValueError("；".join(errors))


def _date_bounds(values: pd.Series) -> tuple[str | None, str | None]:
    """返回一个分块中有效日期的最小/最大 ISO 日期；无有效值时返回 None。"""
    try:
        parsed = pd.to_datetime(values, errors="coerce")
    except Exception:
        return None, None
    parsed = parsed.dropna()
    if parsed.empty:
        return None, None
    return parsed.min().date().isoformat(), parsed.max().date().isoformat()


def inspect_one_file(path: Path) -> dict[str, Any]:
    """分块统计一个 CSV；读取失败时保留失败记录而不中断整体盘点。"""
    matched = FILE_PATTERN.fullmatch(path.name)
    assert matched is not None
    stat = path.stat()
    record: dict[str, Any] = {
        "file_name": path.name,
        "stock_code": f"{matched.group('market_prefix').lower()}.{matched.group('code')}",
        "market_prefix": matched.group("market_prefix").lower(),
        "file_size_bytes": stat.st_size,
        "modified_time": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).astimezone().isoformat(timespec="seconds"),
        "row_count": 0,
        "column_count": 0,
        "columns": "",
        "min_date": None,
        "max_date": None,
        "read_status": "ok",
        "error_message": "",
    }
    if stat.st_size == 0:
        record.update(read_status="empty_file", error_message="文件大小为 0 字节")
        return record

    try:
        columns, encoding = _read_header(path)
        date_column = _find_column(columns, DATE_CANDIDATES)
        code_column = _find_column(columns, CODE_CANDIDATES)
        record["column_count"] = len(columns)
        record["columns"] = " | ".join(columns)

        # 仅读取一个必要字段：日期优先；无日期时读取首列，以避免整个文件载入内存。
        value_column = date_column or (columns[0] if columns else None)
        if value_column is None:
            record.update(read_status="read_error", error_message="CSV 表头为空")
            return record

        minimum: str | None = None
        maximum: str | None = None
        for chunk in pd.read_csv(
            path,
            usecols=[value_column],
            chunksize=CHUNK_SIZE,
            encoding=encoding,
            on_bad_lines="error",
        ):
            record["row_count"] += len(chunk)
            if date_column is not None:
                chunk_min, chunk_max = _date_bounds(chunk[date_column])
                if chunk_min is not None and (minimum is None or chunk_min < minimum):
                    minimum = chunk_min
                if chunk_max is not None and (maximum is None or chunk_max > maximum):
                    maximum = chunk_max
        record["min_date"] = minimum
        record["max_date"] = maximum

        warnings: list[str] = []
        if date_column is None:
            warnings.append("缺少日期字段")
        if code_column is None:
            warnings.append("缺少股票代码字段，已使用文件名提取 stock_code")
        if warnings:
            record["read_status"] = "warning_missing_key_field"
            record["error_message"] = "；".join(warnings)
    except Exception as exc:
        record.update(read_status="read_error", error_message=f"{type(exc).__name__}: {exc}")
    return record


def build_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    """聚合文件盘点记录，形成可序列化摘要。"""
    field_distribution = Counter(record["columns"] for record in records if record["columns"])
    readable = [record for record in records if record["read_status"] in {"ok", "warning_missing_key_field"}]
    valid_dates = [record["min_date"] for record in readable if record["min_date"]]
    max_dates = [record["max_date"] for record in readable if record["max_date"]]
    bad_records = [record for record in records if record["read_status"] != "ok"]
    total_bytes = sum(int(record["file_size_bytes"]) for record in records)

    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "raw_data_mode": "root_csv",
        "csv_count": len(records),
        "total_records": sum(int(record["row_count"]) for record in readable),
        "market_distribution": {
            "sh_count": sum(record["market_prefix"] == "sh" for record in records),
            "sz_count": sum(record["market_prefix"] == "sz" for record in records),
        },
        "total_size_bytes": total_bytes,
        "total_size_mb": round(total_bytes / 1024**2, 2),
        "total_size_gb": round(total_bytes / 1024**3, 3),
        "start_date": min(valid_dates) if valid_dates else None,
        "end_date": max(max_dates) if max_dates else None,
        "field_structure_distribution": [
            {"columns": columns, "file_count": count}
            for columns, count in sorted(field_distribution.items(), key=lambda item: (-item[1], item[0]))
        ],
        "bad_file_count": len(bad_records),
        "bad_file_status_distribution": dict(sorted(Counter(record["read_status"] for record in bad_records).items())),
    }


def _json_safe(value: Any) -> Any:
    """递归替换非有限浮点数，确保 JSON 严格有效。"""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def write_outputs(records: list[dict[str, Any]], summary: dict[str, Any], config: dict[str, Any]) -> dict[str, Path]:
    """写入新增盘点结果；不会写入 raw_data_dir 或旧 src/outputs 目录。"""
    audit_dir = config["_audit_data_dir_path"]
    output_dir = config["_output_data_dir_path"]
    platform_data_dir = config["_platform_data_dir_path"]
    reports_dir = config["_reports_dir_path"]
    for directory in (audit_dir, output_dir, platform_data_dir, reports_dir):
        directory.mkdir(parents=True, exist_ok=True)

    inventory_path = audit_dir / "inventory_files.csv"
    bad_path = audit_dir / "bad_files.csv"
    summary_path = output_dir / "data_inventory_summary.json"
    overview_path = platform_data_dir / "overview.json"
    report_path = reports_dir / "数据资产盘点报告.md"
    fieldnames = [
        "file_name", "stock_code", "market_prefix", "file_size_bytes", "modified_time",
        "row_count", "column_count", "columns", "min_date", "max_date", "read_status", "error_message",
    ]

    with inventory_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    with bad_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(record for record in records if record["read_status"] != "ok")
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(_json_safe(summary), handle, ensure_ascii=False, indent=2, allow_nan=False)

    overview = {
        "csv_count": summary["csv_count"],
        "total_records": summary["total_records"],
        "sh_count": summary["market_distribution"]["sh_count"],
        "sz_count": summary["market_distribution"]["sz_count"],
        "start_date": summary["start_date"],
        "end_date": summary["end_date"],
        "total_size_gb": summary["total_size_gb"],
        "bad_file_count": summary["bad_file_count"],
        "generated_at": summary["generated_at"],
    }
    with overview_path.open("w", encoding="utf-8") as handle:
        json.dump(_json_safe(overview), handle, ensure_ascii=False, indent=2, allow_nan=False)

    structures = summary["field_structure_distribution"]
    structure_lines = "\n".join(
        f"- {item['file_count']} 个文件：`{item['columns']}`" for item in structures
    ) or "- 未识别到可读取的字段结构。"
    report = f"""# 数据资产盘点报告

## 盘点范围

本次只读扫描 `config.json` 指定的根目录原始 CSV，未移动、修改或删除原始行情文件。

## 数据规模

- CSV 文件数：{summary['csv_count']}（沪市 {summary['market_distribution']['sh_count']}，深市 {summary['market_distribution']['sz_count']}）
- 文件总大小：{summary['total_size_mb']} MB（{summary['total_size_gb']} GB）
- 可读取文件总记录数：{summary['total_records']}
- 交易日期范围：{summary['start_date'] or '未识别'} 至 {summary['end_date'] or '未识别'}

## 字段结构分布

{structure_lines}

## 异常文件

- 异常或需关注文件数：{summary['bad_file_count']}
- 状态分布：{json.dumps(summary['bad_file_status_distribution'], ensure_ascii=False)}
- 明细见 `data/audit/bad_files.csv`。缺少股票代码字段时已由文件名提取代码，但仍会列入需关注文件。

## 后续建议

1. 以本次盘点结果为输入，执行 Spark 清洗和数据质量审计。
2. 将日期、证券代码、价格、成交量、成交额、换手率和涨跌幅统一为标准字段。
3. 对异常记录采用可追溯规则处理，保留原始 CSV 不变。

> 本报告仅用于课程实验的数据资产管理，不构成投资建议。
"""
    report_path.write_text(report, encoding="utf-8")
    return {
        "inventory": inventory_path,
        "bad_files": bad_path,
        "summary": summary_path,
        "overview": overview_path,
        "report": report_path,
    }


def main() -> None:
    config = load_config()
    files = find_raw_csv_files(config)
    print(f"发现原始 CSV：{len(files)} 个；开始只读分块盘点（chunksize={CHUNK_SIZE}）…")
    records: list[dict[str, Any]] = []
    for index, path in enumerate(files, start=1):
        records.append(inspect_one_file(path))
        if index % 100 == 0 or index == len(files):
            print(f"已完成：{index}/{len(files)}")

    summary = build_summary(records)
    paths = write_outputs(records, summary, config)
    print("盘点完成")
    print(f"  文件数：{summary['csv_count']}（沪市 {summary['market_distribution']['sh_count']}，深市 {summary['market_distribution']['sz_count']}）")
    print(f"  总记录数：{summary['total_records']}")
    print(f"  日期范围：{summary['start_date']} 至 {summary['end_date']}")
    print(f"  异常/关注文件：{summary['bad_file_count']}")
    print(f"  摘要文件：{paths['summary']}")


if __name__ == "__main__":
    main()
