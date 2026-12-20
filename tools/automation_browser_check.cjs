// Run with Node and Playwright against the actual offline catalogues.
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
const fs=require("node:fs");
const assert=require("node:assert/strict");
const root=path.resolve(__dirname,"..");
const base=pathToFileURL(path.join(root,"Saves","Automation and artificial intelligence","Open the supplement.html"));
const proof=path.join(root,".local","automation-publication");
fs.mkdirSync(proof,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{})});
  const errors=[];
  try {
    const page=await browser.newPage({viewport:{width:1120,height:835}});
    page.setDefaultTimeout(5000);
    page.on("pageerror",e=>errors.push(String(e)));
    page.on("requestfailed",r=>errors.push(r.url()));
    await page.goto(base.href);
    const data=await page.evaluate(()=>window.automationData);
    await page.evaluate(()=>document.fonts.ready);
    assert.equal(await page.locator("article").count(),4);
    assert.equal(await page.locator("#gate").getAttribute("href"),data.paths.dictionary+"#word-15482");
    await page.screenshot({path:path.join(proof,"reader.png")});
    await page.setViewportSize({width:390,height:795});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.setViewportSize({width:1120,height:835});
    for (const [kind,url] of Object.entries(data.paths)) {
      const reciprocal=kind==="reciprocal";
      const target=new URL(url,base);
      const ids=data.ids[kind];
      await page.goto(target.href+"#word-"+ids.at(-1));
      const search=page.locator(reciprocal?"#q":"#query");
      const hits=page.locator(reciprocal?"#list a":"#hits a");
      const detail=page.locator("#entry .automation");
      await detail.waitFor();
      await page.evaluate(()=>document.fonts.ready);
      assert.equal(await detail.locator("h2").innerText(),data.entries.at(-1).roman);
      assert.equal(await detail.locator("blockquote").count(),kind==="thesaurus"?4:1);
      assert.match(await detail.locator("a[href*='.pdf#']").getAttribute("href"),/#page=4$/);
      await page.screenshot({path:path.join(proof,kind+".png")});
      for(const [i,e] of data.entries.entries()){
        const extra=e.key==="artificial_intelligence"?["Robot+Alien+Baby"]:e.key==="automation"?["ef'irdãth"]:[];
        for (const q of [e.label,e.roman,e.form,...e.aliases,...extra]) {
          await search.fill(q);
          assert.equal(await hits.first().getAttribute("href"),"#word-"+ids[i],kind+" "+q);
          if(q==="AI" && kind==="dictionary")assert(await page.locator("#hits a[href='#word-8597']").count());
        }
        await hits.first().click();
        await page.waitForFunction(name=>document.querySelector("#entry .automation h2")?.textContent===name,e.roman);
        assert((await detail.innerText()).includes(e.example.english));
        for(const [id,name] of data.neighbours[kind][e.key]){
          const back=page.locator("#entry a[href='#word-"+ids[i]+"']");
          await detail.locator("a[href='#word-"+id+"']").first().click();
          await back.first().waitFor();
          await back.first().click();
          await detail.waitFor();
          assert.equal(await detail.locator("h2").textContent(),e.roman,name);
        }
      }
      if (reciprocal) {
        await page.selectOption("#kind","new");
        await page.selectOption("#grammar","noun");
        assert.equal(await hits.first().getAttribute("href"),"#word-"+ids.at(-1));
      }
      console.log(kind, "passed");
    }
    assert.deepEqual(errors,[]);
  } finally {
    if(errors.length)console.error(errors.slice(0,6));
    await browser.close();
  }
})().catch(err=>{console.error(err);process.exitCode=1});
