const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
const out=path.resolve('..');
const names=['Porcelain','Meridian'];
const sample=10*3600+7*60+47;
(async()=>{
  const b=await chromium.launch({headless:true,executablePath:browserPath});
  try {
    const p=await b.newPage({viewport:{width:1450,height:740}});
    p.on('pageerror',e=>console.error(e));
    await p.setContent('<style>*{margin:0}svg{display:block;width:100%}body{background:#ede9e0;display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:24px}</style><main></main><main></main>');
    await p.addScriptTag({path:'clock-core.js'});await p.addScriptTag({path:'snapshot.js'});
    await p.evaluate(t=>{
      window.clocks=[...document.querySelectorAll('main')].map((host,i)=>makeLunarClock(DialArt,i,'face'+i)(host));
      clocks.forEach(fn=>fn(t,lunarReading(new Date(Date.UTC(2026,11,17,7,0,t)))));
    },sample);
    await p.screenshot({path:'trial.png'});
    for(const t of [0,43200,86399]){
      await p.evaluate(t=>clocks.forEach(fn=>fn(t,lunarReading(new Date(Date.UTC(2026,11,17,7,0,t))))),t);
      await p.screenshot({path:'trial'+t+'.png'});
    }
    if(process.argv.includes('--export')){
      await p.evaluate(t=>{clocks.forEach(fn=>fn(t,lunarReading(new Date(Date.UTC(2026,11,17,7,0,t)))));document.body.style='display:block;padding:0;background:transparent'},sample);
      const files=await p.locator('svg').evaluateAll(els=>els.map(el=>nativeSnapshot(el)));
      for(const [i,name] of names.entries()){
        const svgFile=path.join(out,name+'.svg');
        fs.writeFileSync(svgFile,files[i]);
        const q=await b.newPage({viewport:{width:2000,height:2000}});
        await q.goto(pathToFileURL(svgFile).href);
        await q.screenshot({path:path.join(out,name+'.png'),omitBackground:true});
        await q.close();
      }
    }
  } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
