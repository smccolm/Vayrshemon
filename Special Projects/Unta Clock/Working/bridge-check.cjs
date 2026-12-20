const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
  const b=await chromium.launch({headless:true,executablePath:browserPath});
  try{
    const page=await b.newPage({viewport:{width:736,height:720}});
    const errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    await page.goto(pathToFileURL(process.argv[2]).href);
    const frame=page.frameLocator('iframe').first();
    await frame.locator('#moon-hands').fill('36467');
    const dial=frame.locator('[data-variant="Meridian"] svg');
    const light=dial.locator('[data-reflection="1"]');
    const digits=dial.locator('[data-counter]');
    const ref=await digits.evaluate(e=>e.outerHTML);
    await page.waitForTimeout(450);
    const state=await dial.evaluate(e=>e.outerHTML);
    const paper=await dial.screenshot();
    const {PNG}=require('pngjs');
    // Chromium can antialias curved clip edges differently after a partial repaint.
    async function checkStill(){
      assert.equal(await dial.evaluate((e,expected)=>e.outerHTML===expected,state),true);
      const a=PNG.sync.read(paper),b=PNG.sync.read(await dial.screenshot());
      assert.equal(a.width,b.width);assert.equal(a.height,b.height);
      let changed=0,max=0;
      for(let i=0;i<a.data.length;i+=4){
        const delta=Math.max(...[0,1,2].map(j=>Math.abs(a.data[i+j]-b.data[i+j])));
        if(!delta)continue;
        max=Math.max(max,delta);changed++;
        const x=i/4%a.width, y=Math.floor(i/4/a.width);
        assert(Math.abs(x-a.width/2)>=.265*a.width && Math.abs(y-a.height/2)<.073*a.height);
      }
      console.log({edgePixels:changed,maxChannelDifference:max});
      assert(changed<=250 && max<=16);
    }
    await dial.hover({position:{x:50,y:210}});
    await page.waitForTimeout(330);
    const left=await light.getAttribute('gradientTransform');
    assert.match(left,/^translate\(-/);
    assert(!(await dial.screenshot()).equals(paper));
    await dial.hover({position:{x:430,y:210}});
    await page.waitForTimeout(330);
    const right=await light.getAttribute('gradientTransform');
    assert.match(right,/^translate\([1-9]/);
    assert.equal(await digits.evaluate(e=>e.outerHTML),ref);
    await page.mouse.move(2,2);
    await page.waitForTimeout(1100);
    assert.equal(await light.getAttribute('gradientTransform'),null);
    await checkStill();
    await page.emulateMedia({reducedMotion:'reduce'});
    await dial.hover({position:{x:80,y:210}});
    await page.waitForTimeout(180);
    await checkStill();
    assert.deepEqual(errors,[]);
    console.log({left,right,fixedNumerals:true,returnedToRest:true,reducedMotion:true});
  }finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
