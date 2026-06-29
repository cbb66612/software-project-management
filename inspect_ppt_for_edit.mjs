import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const ppt='source_for_optimization.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(ppt));
console.log((await p.inspect({kind:'slide,textbox,shape',maxChars:30000})).ndjson);
