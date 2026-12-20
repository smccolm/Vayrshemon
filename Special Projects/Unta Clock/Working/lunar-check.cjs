/* Re-render the exported Meridian dial with the sky removed. Its Moon must
   have the same interior pixels against the real vault and no vault. */
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const sharp=require('sharp');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try{
  const p=await b.newPage({viewport:{width:2000,height:2000}});
  await p.goto(pathToFileURL('../Meridian.svg').href);
  await p.evaluate(()=>{
   const g=document.querySelector('[data-lunar-disk]');
   g.parentNode.parentNode.replaceChildren(g.parentNode);
  });
  const pixels=async img=>sharp(img).ensureAlpha().raw().toBuffer();
  const isolated=await pixels(await p.screenshot({omitBackground:true}));
  const complete=await pixels('../Meridian.png');
  let inside=0,changed=0;
  for(let y=1246;y<1486;y++)for(let x=880;x<1120;x++){
    if(Math.hypot(x+.5-1000,y+.5-1366)>=118)continue;
    const i=4*(y*2000+x);
    inside++;
    if(isolated[i+3]!==255 || isolated.readUInt32LE(i)!==complete.readUInt32LE(i))changed++;
  }
  assert(inside>43000);assert.equal(changed,0);
  const result={radiusPx:120,ignoredAntialiasMarginPx:2,inside,changed};
  console.log(result);fs.writeFileSync('lunar-check.json',JSON.stringify(result,null,2));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
