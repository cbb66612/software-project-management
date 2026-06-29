import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';
try {
  const p=await PresentationFile.importPptx(await FileBlob.load('template-starter.pptx'));
  const s=p.slides.getItem(0);
  const out={items:s.shapes.items.map(e=>({type:e.type,id:e.id,data:e.data,keys:Object.keys(e),proto:Object.getOwnPropertyNames(Object.getPrototypeOf(e))}))};
  await fs.writeFile('debug-artifact.json',JSON.stringify(out,null,2));
} catch(e) { await fs.writeFile('debug-artifact-error.txt',e.stack||String(e)); }
