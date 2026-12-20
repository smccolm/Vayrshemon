const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try {
 const p=await b.newPage({viewport:{width:1280,height:500}});
 await p.goto(pathToFileURL('../Unta clocks.html').href);
 const info=await p.evaluate(()=>{
    choose('pause');
    const days=['2026-12-09T00:52','2026-12-17T05:42','2026-12-24T01:28','2026-12-30T18:59'];
    const events=days.map((time,i)=>{
       const actual=Ephemeris.SearchMoonPhase(i*90,new Date(Date.parse(time+'Z')-3600000),.1).date;
       return {publishedUTC:time,actual:actual.toISOString(),deltaSeconds:(+actual-Date.parse(time+'Z'))/1000};
    });
    const readings=Array.from({length:365},(_,i)=>lunarReading(new Date(Date.UTC(2026,0,i+1,17,7,47))));
    const previews=['09T00:52','12T21:00','17T05:42','20T17:00','24T01:28','27T08:00','30T18:59'].map(x=>'2026-12-'+x+'Z').concat('2027-01-03T20:30Z');
    const grid=document.createElement('div');
    grid.style='display:grid;grid-template-columns:repeat(8,1fr);width:1280px;background:#e6dfd5';
    const tests=[];
    for(const iso of previews){
      const d=new Date(iso);
      show(d);
      const results=[];
      const moon=lunarReading(d);
      const tile=document.createElement('div');
      for(const [index,svg] of [...document.querySelectorAll('.face svg')].entries()){
        if(svg.dataset.lunarUtc!==d.toISOString())throw Error('Wrong date');
        const sub=svg.cloneNode(true);
        const lit=sub.querySelector('[data-lit]');
        const cnv=document.createElement('canvas');
        cnv.width=cnv.height=600;
        const c=cnv.getContext('2d');
        c.translate(300,300);c.scale(5,5);
        c.rotate(moon.tilt*Math.PI/180);
        c.fill(new Path2D(lit.getAttribute('d')));
        const bytes=c.getImageData(0,0,600,600).data;
        let area=0;
        for(let j=3;j<bytes.length;j+=4)area+=bytes[j];
        results.push(area/(255*Math.PI*90000));
        sub.querySelectorAll('[data-part]').forEach(p=>p.remove());
        sub.setAttribute('viewBox',index===0?'413 596 174 174':'426 547 148 148');
        sub.style='display:block;width:160px';
        const tag='p'+tests.length+'-';
        sub.querySelectorAll('[id]').forEach(g=>g.id=tag+g.id);
        for(const g of sub.querySelectorAll('*'))for(const a of ['href','stroke','fill','clip-path']){
          const v=g.getAttribute(a);if(v?.includes('#dial'))g.setAttribute(a,v.replace('#dial','#'+tag+'dial'));
        }
        tile.append(sub);
      }
      grid.append(tile);tests.push({iso,k:moon.k,tilt:moon.tilt,illuminationFromPath:results});
    }
    document.body.replaceChildren(grid);
    return {events,readings,tests};
 });
 console.log(info.events, info.tests.map(o=>[o.k,o.illuminationFromPath[0]]));
 assert.ok(info.events.every(o=>Math.abs(o.deltaSeconds)<120));
 assert.ok(info.tests.every(o=>o.illuminationFromPath.every(k=>Math.abs(k-o.k)<.001)));
 fs.writeFileSync('ephemeris-check.json',JSON.stringify(info));
 await p.locator('body>div').screenshot({path:'lunation.png'});
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
