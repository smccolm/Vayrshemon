// Build the native widget directly from the gallery SVG. One time only, no
// Chromium or web server is needed when the clock runs.
const {chromium}=require('playwright');
const fs=require('node:fs'), path=require('node:path');
const shell=process.env.CHROME_PATH||'C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
async function extract(){
  const browser=await chromium.launch({headless:true,executablePath:shell});
  try {
    const page=await browser.newPage({viewport:{width:1000,height:1000}});
    await page.setContent('<style>body{margin:0}svg{width:1000px;height:1000px;display:block}</style><main></main>');
    await page.addScriptTag({path:path.resolve('..','clock-core.js')});
    await page.addScriptTag({path:path.resolve('..','snapshot.js')});
    const layers=await page.evaluate(async()=>{
      const host=document.querySelector('main'), result={};
      const instant=new Date('2026-12-17T17:07:47Z');
      const phase=lunarReading(instant);
      const render=async(svg,name,[x,y,w,h]=[0,0,1000,1000],scale=1)=>{
        svg.setAttribute('viewBox',[x,y,w,h].join(' '));
        svg.setAttribute('width',w*scale); svg.setAttribute('height',h*scale);
        const img=new Image();
        const url=URL.createObjectURL(new Blob([nativeSnapshot(svg)],{type:'image/svg+xml'}));
        img.src=url;
        await img.decode();
        const buf=document.createElement('canvas');
        buf.width=w*scale;buf.height=h*scale;
        buf.getContext('2d').drawImage(img,0,0,buf.width,buf.height);
        result[name]=buf.toDataURL().split(',')[1];
        URL.revokeObjectURL(url);
      };
      for(const variant of [0,1]){
        const paint=makeLunarClock(DialArt,variant,'native'+variant)(host);
        paint(36467,phase);
        const view=host.firstElementChild;
        await render(view.cloneNode(true),variant?'reference-M':'reference-P');
        view.querySelector('[data-lit]').remove();
        const content=view.lastElementChild;
        const solo=(...nodes)=>{
          const copy=view.cloneNode(true);
          copy.lastElementChild.replaceChildren(...nodes.map(o=>o.cloneNode(true)));
          return copy;
        };
        if(!variant){
          const hands=[...content.querySelectorAll('[data-part]')];
          const hub=[]; for(let el=hands[2].nextElementSibling;el;el=el.nextElementSibling)hub.push(el);
          await render(solo(...hub),'hub',[474,474,52,52],3);
          hub.forEach(el=>el.remove());
          for(const hand of hands){
            hand.removeAttribute('transform');
            await render(solo(hand),hand.dataset.part,[468,56,64,544],2);
            hand.remove();
          }
          await render(view.cloneNode(true),'porcelain');
        }else{
          const pointer=content.querySelector('[data-part="day"]');
          pointer.removeAttribute('transform');
          await render(solo(pointer),'pointer',[476,48,48,148],2);
          pointer.remove();
          const counter=content.querySelector('[data-counter]');
          const uses=[...counter.children];
          const origins=uses.map(o=>{
            const m=o.getCTM();
            return new DOMPoint(+o.getAttribute('x')+20,159).matrixTransform(m);
          });
          const placement=[0,2,3,4,5].map(i=>origins[i].x);
          result.digitX=placement;
          const start=placement[0]-4;
          for(let i=0;i<12;i++){
            const copy=solo(counter),group=copy.querySelector('[data-counter]');
            group.replaceChildren(group.firstElementChild);
            group.firstElementChild.setAttribute('href','#native1-b'+i);
            await render(copy,'digit'+i,[start,454,80,96],3);
          }
          counter.replaceChildren(uses[1]);
          const metal=content.querySelector('[data-platinum]');
          const top=[metal,counter,counter.nextElementSibling,counter.nextElementSibling.nextElementSibling];
          for(let i=-14;i<=14;i++){
            const image=solo(...top);
            image.querySelectorAll('[data-reflection]').forEach(s=>s.setAttribute('gradientTransform','translate('+(s.dataset.reflection*i*4)+' 0)'));
            await render(image,'plate'+(i+14),[172,424,656,160]);
          }
          top.forEach(el=>el.remove());
          await render(view.cloneNode(true),'meridian');
        }
      }
      result.moon={k:phase.k,tilt:phase.tilt};
      return result;
    });
    fs.mkdirSync('layers',{recursive:true});
    const {moon,digitX,...images}=layers;
    for(const [name,src] of Object.entries(images))fs.writeFileSync('layers/'+name+'.png',Buffer.from(src,'base64'));
    fs.writeFileSync('layers/positions.txt',digitX.map(x=>(x-4).toFixed(6)).join(' '));
    fs.writeFileSync('reference.json',JSON.stringify({moon,digitX},null,2));
    console.log(Object.keys(images).length,'images',moon,digitX);
  } finally {await browser.close();}
}
extract().catch(e=>{console.error(e);process.exitCode=1;});
