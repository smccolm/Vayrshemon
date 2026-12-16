/* Run the offline player's controls against an in-memory audio clock. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('Palila - Listening room.html','utf8'),els=new Map();
class Element{
 constructor(id){
   Object.assign(this,{id,style:{},btns:[],dataset:{},clientWidth:511,clientHeight:93,paused:true,currentTime:0,readyState:0,classList:{toggle(){}}});
   if(id)els.set(id,this);
 }
 get innerHTML(){return this.html||''}
 set innerHTML(v){
   assert.ok(!/undefined|NaN|Infinity/.test(v),String(v).slice(0,70));
   this.html=v; this.btns=[];
   for(const m of v.matchAll(/<button([^>]*)>/g)){
      const b=new Element();b.dataset.audio=m[1].match(/data-audio="([^"]+)"/)?.[1];this.btns.push(b);
   }
   for(const m of v.matchAll(/href="([^"]+)"/g))assert.ok(fs.existsSync(decodeURIComponent(m[1])),m[1]);
 }
 setAttribute(k,v){this[k]=String(v)}
 getContext(){return {fillRect(...a){assert.ok(a.every(Number.isFinite))}}}
 querySelectorAll(sel){assert.equal(sel,'button');return this.btns}
 getBoundingClientRect(){return {top:1,bottom:720,width:454,left:0}}
 scrollIntoView(){}
 closest(){return this}
 load(){assert.ok(fs.existsSync(this.src));this.readyState=0;this.currentTime=0}
 metadata(){this.readyState=4;this.onloadedmetadata()}
 play(){this.paused=false;this.onplay();return Promise.resolve()}
 pause(){this.paused=true;this.onpause?.()}
 click(){this.onclick()}
}
for(const [,id] of html.matchAll(/ id="([^"]+)"/g))new Element(id);
for(const [name,n] of [['takes',2],['layer',3],['tabs',5]])els.get(name).btns=Array.from({length:n},()=>new Element());
for(const [,href] of html.matchAll(/(?:src|href)="([^"]+)"/g)){
  if(href.startsWith('https:'))continue;
  if(href.startsWith('#'))assert.ok(els.has(href.substring(1)),href);
  else assert.ok(fs.existsSync(decodeURIComponent(href)),href);
}
const doc={getElementById:id=>{assert.ok(els.has(id),id);return els.get(id)},body:new Element(),addEventListener(){}};
const ctx=vm.createContext({document:doc,window:{addEventListener(){},devicePixelRatio:1.3},console,atob,requestAnimationFrame:()=>1,cancelAnimationFrame(){},assert,fs});
for(const [,file] of html.matchAll(/<script defer src="([^"]+)"/g))vm.runInContext(fs.readFileSync(file,'utf8'),ctx,{filename:file});
vm.runInContext("("+function test(){
 const pressBtn=(id,n)=>buttons(id)[n].click();
 function loaded(){if(audio.readyState===0)audio.metadata();assert.ok(fs.existsSync(el('spec').src));assert.equal(el('suno').href,songs[take].url);assert.equal(pos(),audio.currentTime)}
 loaded();
 for(let i=0;i<2;i++){
    pressBtn('takes',i);loaded();
    assert.ok(songs[i].url.endsWith(songs[i].id));
    assert.equal(timings[i].length,81);assert.equal(commentary[i][0][0],0);
    for(const series of [timings[i],commentary[i].map(c=>c[0]),pts.map(row=>row[i])]){
       assert.ok(series.every((t,n)=>t>=0&&t<=len()&&(!n||t>series[n-1])));
    }
    for(let t=0;t<len();t+=.7)assert.ok(Math.abs(align(1-i,align(i,t))-t)<1e-6);
    for(const l of [2,0,1]){
       pressBtn('layer',l);loaded();assert.ok(Math.abs(peaks.length/100-len())<.02);
       assert.equal(layer,l);
    }
    pressBtn('tabs',1);
    assert.equal(buttons('content').length,commentary[i].length);
    buttons('content').forEach((target,k)=>{
       el('content').onclick({target});loaded();assert.equal(activeCue,k);assert.equal(audio.paused,false);assert.equal(range,null);
       assert.equal(pos(),commentary[i][k][0]);assert.equal(target['aria-current'],'true');
    });
    const states=[0,0,0];for(let k=1;k<=81;k++)states[readingState(i,k)]++;
    console.log('Take',i+1,commentary[i].length,'cues passed. Line states',states);
 }
 for (const k of [0,2,3,4]){
   pressBtn('tabs',k);const bs=buttons('content');
   assert.equal(bs.length,[22,0,162,3,0][k]);
   for(const target of bs){
      const [i,l,a,b]=target.dataset.audio.split(',').map(Number);
      assert.ok(a>=0&&b>a&&b<=songs[i].length);
      el('content').onclick({target});loaded();assert.equal(take,i);assert.equal(layer,l);assert.equal(pos(),a);
      assert.equal(audio.paused,false);assert.equal(range[1],b);
      el('zoom').click();assert.ok(left<=a&&right>=a);el('loop').click();
      audio.currentTime=b+.02;tick();assert.equal(pos(),a);assert.equal(audio.paused,false);
      el('loop').click();audio.currentTime=b+.02;tick();assert.equal(pos(),b);assert.equal(audio.paused,true);
      el('toggle').click();assert.equal(pos(),a);el('toggle').click();el('zoom').click();
   }
   console.log('Panel',k,'passed for',bs.length,'cue buttons');
 }
 el('seek').oninput({target:{value:'100'}});assert.equal(range,null);assert.equal(pos(),100);
 el('next').click();assert.equal(pos(),105);el('prev').click();assert.equal(pos(),100);
 el('rate').click();el('toggle').click();
 for(let j=0;j<2;j++){
   const t=align(take,pos());pressBtn('takes',1-take);loaded();assert.ok(Math.abs(pos()-t)<1e-6);
   for(const l of [1,2,0]){pressBtn('layer',l);loaded();assert.equal(pos(),t);assert.equal(audio.playbackRate,.78);assert.equal(audio.paused,false)}
 }
 console.log('Track and layer switches, navigation, linked assets, speed, loop, playback and zoom passed.');
}.toString()+")()",ctx);
