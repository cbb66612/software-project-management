import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';

const root = 'D:/cbb/研一课程作业/研一下/大数据技术与应用/20260310';
const work = 'C:/Users/31000/AppData/Local/Temp/codex-presentations/final_defense_midterm_style/tmp';
const input = `${root}/基于A股历史数据的可视化分析与价格预测研究.pptx`;
const out = `${root}/期末汇报_基于Spark的A股历史行情分析与智能预测平台_民大答辩版.pptx`;
const qa = `${work}/qa/final`;

async function bytes(path) {
  const b = await fs.readFile(path);
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
}

const plan = {
  1: ['基于Spark的A股历史行情分析\n与智能预测平台', '小组成员：崔冰冰、唐琳', '指导老师：孙娜'],
  2: ['目录','01','项目升级与问题定义','从期中原型走向真实大数据平台','02','数据资产与治理','5,477份CSV的统一规范与质量审计','03','Spark全市场处理','批量读入、清洗、聚合与统计输出','04','市场洞察与风险监测','规模、收益、波动和高风险股票识别','05','预测模型与评估','线性回归、随机森林、ARIMA对比','06','Web平台展示','面向非专业用户的指标解释与可视化','07','总结与展望','成果、局限与下一步改进'],
  3: ['从“单股分析”到“全市场平台”','期中阶段验证了A股可视化与价格预测的可行性；期末阶段进一步完成 5,477 份原始数据的治理、Spark 批处理、全市场洞察、风险监测、三模型对比与可运行 Web 平台。'],
  4: ['项目价值与期末目标','研究价值','以大规模真实A股历史行情为对象，建立“数据资产—Spark处理—分析洞察—预测评估—平台展示”的完整链路。','工程价值','将离线计算结果组织为可追溯文件，并接入 Web 页面，让非专业用户也能理解市场趋势、风险提示和预测结果。','答辩目标','用真实数据说明完成了哪些工作、结果是否可靠、系统能解决什么问题；不把模型结果包装成投资建议。','课程契合','覆盖HDFS/Spark处理、数据清洗、统计分析、机器学习与可视化展示等课程关键环节。'],
  5: ['数据资产盘点与质量审计','数据规模','5,477','股票CSV文件','17,690,167','原始记录','1990-12-19','最早交易日','2026-03-10','最新交易日','数据字段','代码、日期、开高低收、成交量、成交额、换手率、涨跌幅等核心字段统一进入字段字典。','质量结果','缺失代码/日期为0；无重复记录；1059条无效收盘价进入清洗规则处理。','风险隔离','5,216条绝对涨跌幅超过30%的异常样本单独审计，避免它们夸大波动率。'],
  6: ['Spark全市场处理技术路线','原始CSV','5,477份文件','字段标准化','日期与数值转换','质量过滤','异常值隔离','全市场聚合','年度/日度统计','风险计算','波动率与换手率','模型数据集','训练/测试按时间切分','结果服务','CSV/PNG/JSON接入平台','数据层','原始A股历史行情；统一代码、日期与数值字段，并保留审计痕迹。','处理层','Spark 3.5.8 本地集群批量读取，完成清洗、聚合、统计和风险指标计算。','应用层','输出市场概览、趋势图、风险榜、模型评估与 Web 可视化页面，形成可复核的数据链路。'],
  7: ['数据治理：让结果可追溯','治理规则','字段规范','统一日期格式、股票代码、数值类型；保留原始文件和清洗后结果。','质量检查','检查空文件、字段不一致、缺失日期/代码、无效价格、重复键与极端收益。','异常隔离','不直接删除极端涨跌；将其输出为异常样本，用于解释风险计算中的口径选择。','可追溯输出','形成库存清单、字段字典、清洗规则与质量报告，作为后续统计和建模的共同输入。'],
  8: ['Spark处理：从文件集合到市场指标','读取','批量加载CSV','清洗','类型转换与有效性过滤','聚合','按日期/年度/股票统计','输出','概览、日度、年度、风险表','处理原则','以全市场数据为主，单股数据用于模型样本；每一步均保留可复跑脚本与结果文件。','主要产出','市场概览表、年度市场统计表、日度统计表、股票波动率表和风险候选清单。'],
  9: ['全市场洞察：规模、收益与波动','Figure 1: 市场规模变化','2015—2025年，股票数量由2,878增至5,467；样本覆盖范围持续扩大。','Figure 2: 年度收益—波动','收益率与波动率必须同时看：上涨并不等于低风险，2020—2021年波动明显抬升。','Figure 3: 平台解读','市场分析不只回答“涨没涨”，还回答“稳不稳”“活跃度如何”。'],
  10: ['风险监测：用稳健口径筛选高波动股票','风险定义','风险不等于“涨跌幅最大”。本项目综合日波动率、换手率与95%绝对收益分位数。','筛选范围','使用2015年后股票样本；有效收盘价；剔除绝对涨跌幅超过30%的极端记录；每只股票至少200个交易日。','风险分层','按指标分位数划分低/中/高风险，并输出风险得分；结果用于教学分析而非投资建议。','高风险样本','部分新股或高换手股票具有较高日波动率，例如 sz.301357 的日波动率约5.42%。','解释边界','风险榜反映历史样本特征，不代表未来收益或确定性风险判断。'],
  11: ['预测模型设计：三类方法对比','方法A：线性回归','Linear Regression','可解释的基线模型','输入特征','前一日收盘价、均线、成交量等特征；目标为下一交易日收盘价。','优势','训练快、结构清晰，适合作为基线参照。','方法B：随机森林','Random Forest','非线性集成模型','输入特征','与线性回归使用同一组输入特征，便于横向比较。','优势','可学习非线性关系，但对时间依赖的表达有限。','方法C：ARIMA','Time Series Model','经典时间序列方法','输入特征','仅使用历史价格序列，刻画自回归、差分与移动平均关系。','优势','适合观察序列趋势；长区间递推预测会累积误差。'],
  12: ['实验设计与评价口径','1','数据划分','按时间顺序切分：2,141条训练样本、536条测试样本，避免未来信息进入训练。','2','模型训练','线性回归与随机森林使用相同特征；ARIMA仅使用历史收盘价序列。','3','模型预测','输出测试区间预测值，并保留真实值—预测值明细，支持复核。','4','结果评估','MAE、RMSE、R²与预测曲线共同判断，避免只看单一指标。','评估指标','MAE 衡量平均绝对偏差；RMSE 对大误差更敏感；R²衡量对价格水平的拟合程度。','模型性能对比','模型','MAE','RMSE','R²','线性回归','0.1139','0.1612','0.9943','随机森林','0.1436','0.1995','0.9912','ARIMA(5,1,0)','3.5207','4.1132','-2.7307','结果解读','当前ARIMA采用测试期多步递推，误差会累积；因此不能与一步预测结果简单等同，后续将补充滚动一步预测和朴素基线。'],
  13: ['模型结果展示：预测曲线与误差对比','Figure 1: 三模型预测曲线','线性回归与随机森林在当前下一日预测设定中更贴近真实价格；曲线用于观察不同模型的偏差形态。','Figure 2: RMSE对比','RMSE是误差指标，应使用柱状图比较；图中清晰显示当前实验下的相对误差。','关键结论','模型结论','线性回归在当前特征与测试设定下取得最低误差。','方法反思','高R²可能受价格惯性影响，必须补充朴素基线与滚动评估。','适用边界','系统用于课程学习与历史研究，不构成个股买卖建议。'],
  14: ['Web平台：把技术结果转化为可读信息','平台功能','市场概览','将5,477份CSV、股票数量、日期范围、数据更新日期直接展示给用户。','市场洞察','用“涨没涨、稳不稳、活跃度如何”的通俗语言解释年度收益率和波动率。','风险监测','展示风险计算口径、高波动样本及风险等级说明，避免只给一张难懂的排序表。','价格预测','展示三模型指标、预测曲线和实验限制，让用户知道结果从何而来。','工程亮点','Spark结果文件经整理后供前端读取，实现“离线计算—结果文件—可视化页面”的闭环。'],
  15: ['总结与展望','完成情况','完成5,477份CSV的数据资产盘点与治理，使用Spark得到全市场统计、趋势与风险结果。','模型成果','完成线性回归、随机森林、ARIMA三模型实验，输出MAE、RMSE、R²和预测曲线。','系统成果','完成面向普通用户的市场概览、洞察、风险和预测四模块平台原型。','局限','当前ARIMA为长区间递推，比较口径仍需统一；价格预测需要朴素基线、滚动验证和方向准确率补充。','下一步','引入滚动一步预测、更多特征和行业维度；将Spark计算迁移到更完整的集群环境。'],
  16: ['谢谢聆听','基于Spark的A股历史行情分析与智能预测平台','欢迎老师批评指正']
};

const directPlan = {
  1:plan[1],2:plan[2],3:plan[3],4:plan[4],5:plan[5],6:plan[6],7:plan[7],8:plan[8],
  9:['数据清洗与规范化','清洗规则','统一字段名和数据类型；检查缺失值、重复键、无效收盘价和极端涨跌幅。','异常处理','1059条无效收盘价进入过滤规则；5,216条超过30%绝对涨跌幅的记录进入异常审计。','规范化输出','形成清洗规则、字段字典与质量报告；后续市场统计和模型训练均引用治理后的数据集。'],
  10:plan[9],11:plan[10],12:plan[11],13:plan[12],14:plan[13],15:plan[14],16:plan[15],17:plan[16]
};
const presentation = await PresentationFile.importPptx(await FileBlob.load(input));
const inspect = await presentation.inspect({kind:'textbox,shape',maxChars:200000});
const ids = {};
for (const line of inspect.ndjson.split(/\r?\n/)) {
  const m = line.match(/^\{"kind":"textbox","id":"([^"]+)","slide":(\d+)/);
  if (!m) continue;
  (ids[m[2]] ??= []).push(m[1]);
}
for (const [slideNo, texts] of Object.entries(directPlan)) {
  const targets = ids[slideNo] ?? [];
  texts.forEach((value, index) => {
    if (!targets[index]) return;
    const target = presentation.resolve(targets[index]);
    target.text = value;
  });
  // Every mapped text field is explicitly cleared when it is not used by the final narrative.
  for (let i = texts.length; i < targets.length; i++) presentation.resolve(targets[i]).text = '';
}

async function replaceImage(aid, path) {
  try {
    const im = presentation.resolve(aid);
    const frame = im.frame, crop = im.crop, geometry = im.geometry, fit = im.fit;
    await im.replace({blob: await bytes(path), contentType:'image/png', alt:'项目真实计算结果', ...(fit ? {fit} : {})});
    im.frame = frame; im.crop = crop; im.geometry = geometry;
  } catch (e) { console.warn('image replacement skipped', aid, e.message); }
}
await replaceImage('im/qxs72x4n', `${root}/outputs/stage3_market_insights/01_market_scale.png`);
await replaceImage('im/0z61032l', `${root}/outputs/stage3_market_insights/02_return_volatility.png`);
await replaceImage('im/4zidonyd', `${root}/outputs/stage6_model_evaluation/04_three_model_prediction.png`);
await replaceImage('im/fil0rqd4', `${root}/outputs/stage6_model_evaluation/05_three_model_rmse.png`);

await fs.mkdir(qa, {recursive:true});
for (const [i, slide] of presentation.slides.items.entries()) {
  const png = await presentation.export({slide,format:'png',scale:1});
  await fs.writeFile(`${qa}/slide-${String(i+1).padStart(2,'0')}.png`, new Uint8Array(await png.arrayBuffer()));
}
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(out);
console.log(out);
