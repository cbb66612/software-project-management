import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('source_for_optimization.pptx'));
for(const q of ['中期回顾','数据资产规模与质量','风险监测与 Top20','实验结论','Web 平台展示','当前局限']){console.log('QUERY',q);console.log((await p.inspect({kind:'textbox',search:q,maxChars:3000})).ndjson)}
