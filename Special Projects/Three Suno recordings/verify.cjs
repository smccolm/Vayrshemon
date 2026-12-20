/* Offline control tests with a minimal in-memory audio clock and element tree. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('Listening guide.html','utf8'), els=new Map();
class E{
 constructor(id){Object.assign(this,{id,style:{},children:[],dataset:{},listeners:{},clientWidth:480,clientHeight:96,paused:true,currentTime:0});if(id)els.set(id,this)}
 get innerHTML(){return this.markup||''}
 set innerHTML(v){
   this.markup=v; this.children=[]; this.btns=[];
   for(const m of v.matchAll(/<button([^>]*)>/g))this.btns.push(new E(m[1].match(/id="([^"]+)"/)?.[1]));
   if(v.includes('id="sheet"'))new E('sheet')
 }
 setAttribute(k,v){this[k]=String(v)}
 getContext(){return {fillRect(...a){assert.ok(a.every(Number.isFinite))}}}
 append(e){this.children.push(e)}
 insertAdjacentHTML(_,v){this.markup=this.innerHTML+v}
 querySelectorAll(sel){return this.innerHTML.includes(sel==='.cue'?'class="cue"':'class="phrase"')?this.btns.filter(b=>!b.id):[]}
 getBoundingClientRect(){return {top:1,bottom:720,width:454,left:0}}
 scrollIntoView(){}
 addEventListener(name,f){this.listeners[name]=f}
 load(){assert.ok(fs.existsSync(this.src));this.currentTime=0;this.onloadedmetadata()}
 play(){this.paused=false;this.listeners.play();return Promise.resolve()}
 pause(){this.paused=true;this.listeners.pause?.()}
}
for (const [,id] of html.matchAll(/ id="([^"]+)"/g))new E(id);
for(const k of ['layers','tabs'])els.get(k).children=Array.from({length:3},()=>new E());
const doc={getElementById:id=>{assert.ok(els.has(id),id);return els.get(id)},querySelectorAll:sel=>sel==='[data-tune]'?[]:els.get('content').querySelectorAll(sel),addEventListener(){},createElement:()=>new E(),createTextNode:text=>({textContent:text})};
let ctx=vm.createContext({document:doc,window:{addEventListener(){}},location:{hash:''},history:{replaceState(){}},console,innerWidth:1200,innerHeight:880,devicePixelRatio:1.5,atob,requestAnimationFrame:()=>1,cancelAnimationFrame(){},assert,fs});
for(const file of ['audio','notes','player'])vm.runInContext(fs.readFileSync('Media/'+file+'.js','utf8'),ctx,{filename:file+'.js'});
vm.runInContext("("+function test(){
  let total=0;
  for(let i=0;i<3;i++){
    choose(i);assert.equal(index,i);assert.equal(track.waves.length,3);assert.equal(track.url.length,58);
    assert.ok($('content').innerHTML.includes('<svg')&&!/NaN|undefined/.test($('content').innerHTML));
    assert.equal(song.cues[0][0],0);
    for(let j=0;j<3;j++){
      const [a,b]=song.phrase[j];assert.ok(a<b&&b<track.length);
      $('content').querySelectorAll('.phrase button')[j].onclick();
      assert.equal(audio.currentTime,a);assert.equal(audio.paused,false);
      audio.currentTime=a+1;updateTime();
      for(let z of [1,2,0]){
        $('layers').children[z].onclick();assert.equal(layer,z);assert.ok(fs.existsSync($('spectrum').src));assert.equal(audio.currentTime,a+1);assert.equal(audio.paused,false);
      }
      $('zoom').onclick();assert.equal(left,a);assert.equal(right,b);
      $('loop').onclick();audio.currentTime=b+.02;updateTime();assert.equal(audio.currentTime,a);assert.equal(audio.paused,false);
      $('loop').onclick();audio.currentTime=b+.02;updateTime();assert.equal(audio.paused,true);assert.equal(audio.currentTime,b);
      $('go').onclick();assert.equal(audio.currentTime,a);$('go').onclick();$('zoom').onclick();
    }
    openTab(1);
    for(const [n,btn] of $('content').querySelectorAll('.cue').entries()){
      btn.onclick();assert.equal(audio.currentTime,song.cues[n][0]);assert.ok(start<end&&end<=track.length);
      if(n<song.cues.length-1){audio.currentTime=end+.05;updateTime();assert.equal(focused,song.cues[n+1][1])}
      total++;
    }
    openTab(2);assert.equal($('sheet').children.map(el=>el.textContent).join(''),track.sheet);
    $('feature').onclick();assert.equal(audio.currentTime,song.feature[0]);assert.equal(end,song.feature[1]);
    seek.value=20;seek.oninput();assert.equal(audio.currentTime,20);
    $('back').onclick();assert.equal(audio.currentTime,15);
    $('ahead').onclick();assert.equal(audio.currentTime,20);
    console.log(song.name,song.cues.length,'cues, 3 phrase comparisons and all layer transitions passed');
  }
  assert.equal(total,43);
}+")()",ctx);
