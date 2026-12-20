const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try{
   const p=await b.newPage({viewport:{width:736,height:680}});
   p.on('pageerror',e=>console.error(e));
   await p.goto(pathToFileURL(process.argv[2]).href);
   const frame=p.frameLocator('iframe').first();
   await frame.locator('#moon-civil').waitFor({timeout:4000});
   assert.equal(await frame.locator('#moon-live').getAttribute('aria-pressed'),'true');
   const moon=frame.locator('#moon-phase');
   console.log('Current',await moon.innerText());
   console.log(await frame.locator('button').evaluateAll(e=>e.map(x=>[x.getAttribute('aria-label'),x.innerText])));
   await p.screenshot({path:'inline.png',fullPage:true});
   for(let i=0;i<2;i++){
     await frame.locator('#moon-hands').fill(String([86399,43200,864,0][i]));
     await frame.locator('#moon-date').fill(['2026-12-24','2026-12-09'][i]);
     const variant=frame.locator('[data-variant]:visible');
     assert.equal(await variant.count(),1);
     console.log(await variant.getAttribute('data-variant'),await frame.locator('#moon-count').innerText());
     if(i!==1)await frame.getByRole('button',{name:/next/i}).first().click({timeout:2500});
   }
   console.log('After date input',await moon.innerText());
   await p.setViewportSize({width:320,height:650});
   await frame.locator('#moon-live').click();
   assert.equal(await frame.locator('#moon-live').getAttribute('aria-pressed'),'true');
   await p.waitForTimeout(300);
   await p.screenshot({path:'inline-small.png',fullPage:true});
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
