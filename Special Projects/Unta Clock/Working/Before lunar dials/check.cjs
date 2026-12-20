const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try {
 const p=await b.newPage({viewport:{width:1460,height:980},acceptDownloads:true});
 const errors=[];
 p.on('pageerror',e=>{console.error(e);errors.push(e.message)});
 await p.goto(pathToFileURL('../Unta clocks.html').href);
 await p.getByText('Sample',{exact:true}).click({timeout:4000});
 assert.equal(await p.locator('#civil').innerText(),'10:07:47');
 await p.screenshot({path:'desktop.png',fullPage:true});
 for(const width of [1101,1024,721,546,425,390,320]){
   await p.setViewportSize({width,height:850});
   assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'Overflow '+width);
   if(width===390) await p.screenshot({path:'phone.png'});
 }
 await p.locator('nav button').nth(2).click();
 assert.equal(await p.locator('article:visible').count(),1);
 await p.locator('#time').fill('43200');
 assert.equal(await p.locator('#civil').innerText(),'12:00:00');
 await p.locator('article:visible .face').click();
 assert.equal(await p.locator('article:visible').count(),4);
 const [download]=await Promise.all([p.waitForEvent('download'),p.locator('.files a').nth(1).click()]);
 assert.equal(download.suggestedFilename(),'Meridian 12-00-00.svg');
 await download.delete();
 await p.getByText('Last 5 seconds',{exact:true}).click();
 await p.waitForFunction(()=>document.querySelector('#civil').textContent==='00:00:00',null,{timeout:7600});
 await p.locator('#play').click();
 assert.equal(await p.locator('#civil').innerText(),'00:00:00');
 await p.locator('#now').click();
 assert.equal(await p.locator('#now').getAttribute('aria-pressed'),'true');
 await p.locator('#now').click();
 const ok=await p.evaluate(()=>{
   const hosts=Array.from({length:4},()=>document.createElement('div'));
   const fns=hosts.map((h,i)=>makeUntaClock(UntaPaths,i,'check'+i)(h));
   const counters=hosts.map(h=>[...h.querySelectorAll('[data-counter]')].map(g=>[...g.querySelectorAll('use')]));
   const parts=hosts.map(h=>Object.fromEntries([...h.querySelectorAll('[data-part]')].map(g=>[g.dataset.part,g])));
   const read=g=>g.map(x=>x.getAttribute('href').split('-')[1]).reduce((v,n)=>n==='sep'?v:v*12+Number(n.slice(1)),0);
   const angle=(i,key)=>Number(parts[i][key].getAttribute('transform').slice(7,-1));
   const close=(a,b,t,key)=>{if(!Number.isFinite(a)||Math.abs(a-b)>0.000051)throw Error(t+' '+key+' '+a+' vs '+b)};
   const start=performance.now();
   for(let t=0;t<86400;t++){
     fns.forEach(fn=>fn(t));
     const s=t%60,m=(t-s)/60%60,h=(t-60*m-s)/3600;
     close(read(counters[1][0]),t,t,'Meridian seconds');
     close(read(counters[2][0]),t,t,'Regulator seconds');
     close((angle(2,'blocks')+73.5)/3*1728+(angle(2,'low0')*144+angle(2,'low1')*12+angle(2,'low2'))/30,t,t,'Regulator hands');
     close(read(counters[3][0])*3600+read(counters[3][1])*60+read(counters[3][2]),t,t,'Signal rows');
     close(angle(0,'hour'),30*(h%12+m/60+s/3600),t,'Hour');
     close(angle(0,'minute'),6*(m+s/60),t,'Minute');
     close(angle(0,'second'),6*s,t,'Second');
     close(angle(1,'day')+180,360*(t/86400),t,'Meridian');
     close(angle(3,'pulse0'),360*(t/86400),t,'Signal day');
     close(angle(3,'pulse1'),6*(m+s/60),t,'Signal minute');
     close(angle(3,'pulse2'),6*s,t,'Signal second');
   }
   return {secondsCheckedPerFace:86400,elapsedMs:Math.round(performance.now()-start),midnightPlayback:true,offlineDownload:true,viewportWidths:[1460,1101,1024,721,546,425,390,320]};
 });
 assert.deepEqual(errors,[]);
 console.log(ok);
 fs.writeFileSync('timing.json',JSON.stringify(ok,null,2));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
