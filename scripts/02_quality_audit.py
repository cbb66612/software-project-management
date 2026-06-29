"""根目录原始 A 股 CSV 的只读质量审计。

运行方式：python scripts/02_quality_audit.py
仅写入 data/audit、platform/data 和 reports，不修改原始 CSV。
"""
from __future__ import annotations

import csv, json, math, re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]; CONFIG=ROOT/'config.json'; CHUNK=100_000; SAMPLE_LIMIT=20_000
PAT=re.compile(r'^(sh|sz)\.(\d{6})\.csv$',re.I)
CAND={
 'date':('交易所行情日期','日期','date','trade_date','日期时间'),
 'code':('证券代码','股票代码','code','stock_code','ts_code'),
 'open':('开盘价','open'),'high':('最高价','high'),'low':('最低价','low'),'close':('收盘价','close'),
 'volume':('成交量','volume'),'amount':('成交额','amount'),'turnover':('换手率','turnover','turnover_pct'),'pct':('涨跌幅','pct_chg','pct_change')}
ENC=('utf-8-sig','utf-8','gb18030')
METRICS=('missing_date','missing_code','unparseable_date','missing_close','invalid_close','nonpositive_ohlc','high_lt_low','close_outside_range','duplicate_key','extreme_return','negative_turnover','negative_volume','negative_amount')

def load_config():
    c=json.loads(CONFIG.read_text(encoding='utf-8'))
    for k in ('raw_data_dir','audit_data_dir','platform_data_dir','reports_dir'):
        p=Path(c[k]); c['_'+k]=p if p.is_absolute() else ROOT/p
    if c.get('raw_data_mode')!='root_csv': raise ValueError('仅支持 raw_data_mode=root_csv')
    return c

def load_inventory(config):
    p=config['_audit_data_dir']/'inventory_files.csv'
    if not p.exists(): raise FileNotFoundError(f'缺少盘点结果：{p}')
    return list(csv.DictReader(p.open(encoding='utf-8-sig')))

def detect_columns(columns):
    d={str(x).strip().lstrip('\ufeff').casefold():x for x in columns}; out={}
    for k,vals in CAND.items(): out[k]=next((d[v.casefold()] for v in vals if v.casefold() in d),None)
    return out

def header(path):
    errs=[]
    for e in ENC:
        try: return list(pd.read_csv(path,nrows=0,encoding=e).columns),e
        except Exception as x: errs.append(f'{e}:{type(x).__name__}')
    raise ValueError(';'.join(errs))

def append_sample_records(writer, sample_type, frame, columns, file_name, fallback, counters):
    remaining=SAMPLE_LIMIT-counters[sample_type]
    if remaining<=0 or frame.empty:return
    keep=frame.head(remaining).copy(); keep.insert(0,'issue_type',sample_type); keep.insert(0,'file_name',file_name)
    keep.insert(2,'fallback_stock_code',fallback)
    keep=keep.rename(columns={v:k for k,v in columns.items() if v is not None})
    for row in keep.to_dict('records'): writer[sample_type].writerow({k:row.get(k,'') for k in writer[sample_type].fieldnames})
    counters[sample_type]+=len(keep)

def audit_one_file(path, inventory_row, writers, sample_counts):
    m=PAT.fullmatch(path.name); fallback=f'{m.group(1).lower()}.{m.group(2)}'
    r={'file_name':path.name,'stock_code':fallback,'row_count':0,'read_status':'ok','error_message':'','missing_field':''}; r.update({k:0 for k in METRICS})
    if path.stat().st_size==0: r.update(read_status='empty_file',error_message='文件大小为0'); return r
    try:
        cols,encoding=header(path); c=detect_columns(cols); required=('date','close')
        missing=[k for k in required if c[k] is None]
        if missing: r['missing_field']='|'.join(missing); r['read_status']='warning_missing_field'
        use=[x for x in c.values() if x is not None]
        if not use: raise ValueError('无可审计字段')
        seen=set()
        for x in pd.read_csv(path,usecols=list(dict.fromkeys(use)),chunksize=CHUNK,encoding=encoding,on_bad_lines='error'):
            r['row_count']+=len(x); n=len(x); date_raw=x[c['date']] if c['date'] else pd.Series([pd.NA]*n,index=x.index)
            dates=pd.to_datetime(date_raw,errors='coerce'); miss_date=date_raw.isna()|date_raw.astype(str).str.strip().eq(''); bad_date=(~miss_date)&dates.isna()
            if c['code']:
                code=x[c['code']].astype('string'); miss_code=code.isna()|code.str.strip().eq('')
                key_code=code.fillna(fallback).astype(str)
            else: miss_code=pd.Series([True]*n,index=x.index); key_code=pd.Series([fallback]*n,index=x.index)
            r['missing_date']+=int(miss_date.sum()); r['missing_code']+=int(miss_code.sum()); r['unparseable_date']+=int(bad_date.sum())
            keys=key_code+'|'+dates.dt.strftime('%Y-%m-%d').fillna('')
            dup=keys.duplicated(keep=False)|keys.isin(seen); seen.update(keys[dates.notna()].tolist()); r['duplicate_key']+=int(dup.sum())
            nums={k:pd.to_numeric(x[v],errors='coerce') if v else pd.Series([float('nan')]*n,index=x.index) for k,v in c.items() if k in ('open','high','low','close','volume','amount','turnover','pct')}
            close=nums['close']; missing_close=close.isna(); invalid_close=missing_close|(close<=0); r['missing_close']+=int(missing_close.sum()); r['invalid_close']+=int(invalid_close.sum())
            o,h,l=nums['open'],nums['high'],nums['low']; nonpositive=(o<=0)|(h<=0)|(l<=0)|(close<=0); highlow=(h<l); outside=(close<l)|(close>h)
            r['nonpositive_ohlc']+=int(nonpositive.sum()); r['high_lt_low']+=int(highlow.sum()); r['close_outside_range']+=int(outside.sum())
            extreme=nums['pct'].abs()>30; negto=nums['turnover']<0; negvo=nums['volume']<0; nega=nums['amount']<0
            r['extreme_return']+=int(extreme.sum()); r['negative_turnover']+=int(negto.sum()); r['negative_volume']+=int(negvo.sum()); r['negative_amount']+=int(nega.sum())
            base=pd.DataFrame({'trade_date':date_raw,'source_code':key_code,'close':close,'high':h,'low':l,'pct_change':nums['pct']})
            append_sample_records(writers,'invalid_close',base[invalid_close],c,path.name,fallback,sample_counts)
            append_sample_records(writers,'extreme_return',base[extreme],c,path.name,fallback,sample_counts)
            append_sample_records(writers,'duplicate_key',base[dup],c,path.name,fallback,sample_counts)
            append_sample_records(writers,'price_logic_error',base[highlow|outside],c,path.name,fallback,sample_counts)
            append_sample_records(writers,'missing_key',base[miss_date|miss_code],c,path.name,fallback,sample_counts)
    except Exception as e: r.update(read_status='read_error',error_message=f'{type(e).__name__}: {e}')
    return r

def build_summary(rows):
    total={k:sum(int(x[k]) for x in rows) for k in METRICS}; bad=[x for x in rows if x['read_status']!='ok']
    return {'generated_at':datetime.now().astimezone().isoformat(timespec='seconds'),'csv_count':len(rows),'total_records':sum(int(x['row_count']) for x in rows),'metrics':total,'bad_file_count':len(bad),'bad_file_status_distribution':dict(Counter(x['read_status'] for x in bad))}

def safe(v):
    if isinstance(v,float) and not math.isfinite(v):return None
    if isinstance(v,dict):return {k:safe(x) for k,x in v.items()}
    if isinstance(v,list):return [safe(x) for x in v]
    return v

def write_outputs(rows,summary,config):
    audit,plat,reports=config['_audit_data_dir'],config['_platform_data_dir'],config['_reports_dir']; [p.mkdir(parents=True,exist_ok=True) for p in (audit,plat,reports)]
    fields=['file_name','stock_code','row_count','read_status','error_message','missing_field',*METRICS]
    with (audit/'quality_audit_by_file.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    (audit/'quality_audit_summary.json').write_text(json.dumps(safe(summary),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    q=summary['metrics']; front={'csv_count':summary['csv_count'],'total_records':summary['total_records'],'missing_date_count':q['missing_date'],'missing_code_count':q['missing_code'],'invalid_close_count':q['invalid_close'],'duplicate_key_count':q['duplicate_key'],'extreme_return_count':q['extreme_return'],'price_logic_error_count':q['high_lt_low']+q['close_outside_range'],'bad_file_count':summary['bad_file_count'],'generated_at':summary['generated_at']}
    (plat/'data_quality.json').write_text(json.dumps(front,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    report=f'''# 数据质量审计报告\n\n## 总体情况\n\n本次对 {summary['csv_count']} 个根目录原始 CSV 进行只读分块审计，共扫描 {summary['total_records']} 条记录。异常或字段缺失文件 {summary['bad_file_count']} 个。\n\n## 主要问题\n\n- 缺失日期：{q['missing_date']}；缺失证券代码：{q['missing_code']}；无法解析日期：{q['unparseable_date']}\n- 收盘价缺失或非正：{q['invalid_close']}；OHLC 任一非正：{q['nonpositive_ohlc']}\n- high < low：{q['high_lt_low']}；收盘价不在 [low, high]：{q['close_outside_range']}\n- 重复 code + date：{q['duplicate_key']}；绝对涨跌幅超过 30%：{q['extreme_return']}\n\n## 处理原则\n\n无效价格、缺失日期和重复键属于数据质量问题，后续清洗应隔离或修正。绝对涨跌幅超过 30% 的记录**不应直接删除**：它们先作为极端市场波动样本保留审计，后续可与中美贸易摩擦、政策变化、疫情等事件窗口对照解释。事件窗口内的共同变化只能表述为可能关联，不能据此宣称绝对因果。\n\n风险监测和模型训练应使用审计后的安全数据池；事件冲击分析应保留异常样本，不应将所有异常点一概视为脏数据。建议 Spark 清洗阶段统一字段、剔除无效日期/价格、按 code+date 去重，并保留审计血缘与异常样本。\n\n> 仅用于课程实验，不构成投资建议。\n'''
    (reports/'数据质量审计报告.md').write_text(report,encoding='utf-8')

def main():
    c=load_config(); inv=load_inventory(c); raw=c['_raw_data_dir']; files=[raw/x['file_name'] for x in inv if PAT.fullmatch(x['file_name']) and (raw/x['file_name']).is_file()]
    names={'invalid_close':'invalid_close_records.csv','extreme_return':'extreme_return_records.csv','duplicate_key':'duplicate_key_records.csv','price_logic_error':'price_logic_error_records.csv','missing_key':'missing_key_records.csv'}; fields=['file_name','issue_type','fallback_stock_code','trade_date','source_code','close','high','low','pct_change']; writers={}; handles=[]; counts=Counter()
    for k,n in names.items():
        h=(c['_audit_data_dir']/n).open('w',encoding='utf-8-sig',newline=''); handles.append(h); w=csv.DictWriter(h,fieldnames=fields);w.writeheader();writers[k]=w
    print(f'开始只读质量审计：{len(files)} 个 CSV，chunksize={CHUNK}')
    rows=[]
    try:
        for i,p in enumerate(files,1):
            rows.append(audit_one_file(p,{},writers,counts))
            if i%100==0 or i==len(files):print(f'已完成：{i}/{len(files)}')
    finally:
        for h in handles:h.close()
    s=build_summary(rows);write_outputs(rows,s,c);q=s['metrics'];print('审计完成');print(f"文件={s['csv_count']} 记录={s['total_records']} 无效收盘={q['invalid_close']} 重复键={q['duplicate_key']} 极端收益={q['extreme_return']} 异常文件={s['bad_file_count']}")
if __name__=='__main__':main()
