"""Create stage-1 data asset inventory from the raw A-share CSV collection."""
from pathlib import Path
import csv, json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "data_governance"
FIELDS = [
    ("交易所行情日期", "date", "交易日期", "yyyy-MM-dd，统一转换为日期类型"),
    ("证券代码", "string", "交易所股票代码", "唯一标识，如 sh.600000"),
    ("开盘价/最高价/最低价/收盘价", "double", "日行情价格", "价格须大于 0"),
    ("前收盘价", "double", "上一交易日收盘价", "用于校验涨跌幅"),
    ("成交量/成交额", "double", "市场活跃度", "非负数值"),
    ("换手率", "double", "流动性指标", "百分比"),
    ("涨跌幅", "double", "日收益指标", "百分比"),
    ("滚动市盈率/市净率/市销率/市现率", "double", "估值指标", "允许缺失"),
    ("交易状态/是否ST", "integer", "交易与风险状态", "保留原始编码"),
]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(ROOT.glob("*.csv"))
    header_counts, rows, total_bytes = {}, 0, 0
    earliest, latest = None, None
    malformed, empty_files = 0, 0
    for f in files:
        total_bytes += f.stat().st_size
        with f.open("r", encoding="utf-8-sig", errors="replace", newline="") as h:
            reader = csv.reader(h)
            header = next(reader, None)
            if not header:
                empty_files += 1; continue
            key = "|".join(header); header_counts[key] = header_counts.get(key, 0) + 1
            for row in reader:
                if len(row) != len(header): malformed += 1; continue
                rows += 1
                if row and row[0]:
                    earliest = row[0] if earliest is None or row[0] < earliest else earliest
                    latest = row[0] if latest is None or row[0] > latest else latest
    inventory = {"csv_files":len(files),"raw_rows":rows,"raw_size_gb":round(total_bytes/1024**3,2),"earliest_date":earliest,"latest_date":latest,"header_schemas":len(header_counts),"empty_files":empty_files,"malformed_rows":malformed}
    (OUT/"01_inventory.json").write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding="utf-8")
    with (OUT/"02_field_dictionary.csv").open("w",encoding="utf-8-sig",newline="") as h:
        w=csv.writer(h);w.writerow(["原始字段","标准类型","业务含义","治理规则"]);w.writerows(FIELDS)
    rules = """# 数据治理与清洗规则\n\n1. 统一以 UTF-8-SIG 读取 CSV，日期字段转换为 yyyy-MM-dd。\n2. 股票代码、交易日期为空的记录不进入分析层。\n3. 收盘价为空或小于等于 0 的记录不进入分析层。\n4. 价格、成交量、成交额、换手率、涨跌幅统一转换为 double。\n5. 估值类字段允许缺失，不作为基础行情记录剔除条件。\n6. 分析阶段按“股票代码 + 交易日期”去重；时间序列按日期升序排序。\n7. 早期低覆盖市场样本用于数据覆盖说明；跨年度市场比较主要聚焦 2015 年以后。\n"""
    (OUT/"03_cleaning_rules.md").write_text(rules,encoding="utf-8")
    (OUT/"04_data_quality_report.md").write_text("# 数据资产质量报告\n\n"+"\n".join(f"- {k}: {v}" for k,v in inventory.items())+"\n\n说明：原始行数为文件扫描结果；分析层有效记录数由 Spark 清洗任务单独输出。\n",encoding="utf-8")
    print(inventory)
if __name__=='__main__': main()
