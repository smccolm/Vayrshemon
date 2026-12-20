'use strict';
const $=id=>document.getElementById(id), audio=$('audio'), seek=$('seek');
const layerFiles=['mix','v','b'], layerNames=['Original stereo MP3','Estimated vocals · lead and choir','Estimated backing · residual audio'];
const time=(sec,frac=0)=>{const s=Math.round(Math.max(0,sec)*10**frac)/10**frac;return Math.floor(s/60)+':'+(s%60).toFixed(frac).padStart(frac?3+frac:2,'0')};
const neg=x=>Number(x).toFixed(1).replace('-','−');
const limited=(x,a,b)=>Math.max(a,Math.min(x,b));
let index=0, layer=0, tab=0, song, track, wave, pos=0, start=0, end=0, left=0, right=1, focused='', looping=false, zoom=false, raf=0, request=0, pending=false;
let excerpt=false;
function group(id,i){[...$(id).children].forEach((b,j)=>b.setAttribute('aria-pressed',j===i))}
function duration(t){return time(t.length,2)}
function setLocation(id){try{history.replaceState(null,'','#'+id)}catch(e){}}
function playerView(){
  if(innerWidth<=900)$('player').scrollIntoView({block:'start'});
  else if($('deck').getBoundingClientRect().top<0 || $('player').getBoundingClientRect().bottom>innerHeight+1)$('desk').scrollIntoView({block:'start'});
}
function choose(i,write=true){
  audio.pause();index=i;song=notes[i];track=tracks[i];layer=0;pos=0;tab=0;zoom=false;looping=false;
  $('alert').textContent='';$('number').textContent='Recording 0'+(i+1)+' / 03';$('tonal').textContent=song.tone+' · est.';
  $('songname').textContent=song.name;
  $('specs').innerHTML='<span><b>'+duration(track)+'</b></span><span>≈ <b>'+track.bpm+'</b> BPM</span><span><b>'+neg(track.integrated)+'</b> LUFS</span><span><b>'+neg(track.lra)+'</b> LU range</span>';
  group('songs',i);showTab(0);setCue(0);source(0,false);if(write)setLocation(song.id);
}
function source(next,resume){
  const token=++request, t=pos;
  audio.pause();layer=next;pending=true;
  wave=Uint8Array.from(atob(track.waves[layer]),c=>c.charCodeAt(0));
  $('alert').textContent='';$('layerHint').textContent=layerNames[layer];group('layers',layer);
  const path='Media/'+index+layerFiles[layer];
  $('spectrum').src=path+'.png';
  audio.onloadedmetadata=()=>{
    if(token!==request)return;
    pending=false;
    audio.currentTime=limited(pos,0,track.length);
    paint();
  };
  audio.src=path+'.mp3';audio.load();
  pos=t;view();
  if(resume)play();
}
function play(){
  if(excerpt && pos>=end-.05)jump(start);
  if(pos>=track.length-.02)jump(looping?start:0);
  if(looping && (pos<start || pos>=end))jump(start);
  const attempt=request;
  audio.play().catch(e=>{if(attempt===request && e.name!=='AbortError')$('alert').textContent='Playback unavailable. Open the HTML in a browser with the Media folder beside it.'});
}
function jump(t,reselect=false){
  pos=limited(t,0,track.length);
  if(!pending)audio.currentTime=pos;
  if(reselect && (pos<start || pos>=end))follow();
  paint();
}
function follow(){
  const ix=Math.max(0,song.cues.findLastIndex(c=>c[0]<=pos+.001));
  setCue(ix);
}
function setCue(i){
  const c=song.cues[i];
  focusRange(c[0],song.cues[i+1]?.[0]??track.length,c[1]);
}
function focusRange(a,b,what,short=false){
  excerpt=short;
  start=a;end=b;focused=what;
  $('cueName').textContent=focused;
  $('times').textContent=time(a,1)+' – '+time(b,1);
  document.querySelectorAll('.cue').forEach((el,i)=>el.setAttribute('aria-current',song.cues[i][0]===a && song.cues[i][1]===what));
  view();
}
function audition(a,b,what){
  focusRange(a,b,what,true);jump(a);play();playerView();
}
function view(){
  if(!track)return;
  left=zoom?start:0;right=zoom?end:track.length;
  const span=right-left;
  seek.min=left;seek.max=right;
  $('loop').setAttribute('aria-pressed',looping);$('zoom').setAttribute('aria-pressed',zoom);
  $('spectrum').style.width=100*track.length/span+'%';$('spectrum').style.left=-100*left/span+'%';
  $('region').style.left=100*(start-left)/span+'%';$('region').style.width=100*(end-start)/span+'%';
  const divisions=$('wave').clientWidth>480?6:4;
  $('ticks').innerHTML=Array.from({length:divisions+1},(_,j)=>'<span style="left:'+100*j/divisions+'%">'+time(left+span*j/divisions,span<35?1:0)+'</span>').join('');
  draw();paint();
}
function draw(){
  if(!wave)return;
  const canvas=$('wave'),ctx=canvas.getContext('2d');
  const w=canvas.width=Math.max(1,Math.round(canvas.clientWidth*devicePixelRatio));
  const h=canvas.height=Math.max(1,Math.round(canvas.clientHeight*devicePixelRatio));
  ctx.fillStyle='#38404c';ctx.fillRect(0,h/2,w,1);
  for(let j=0;j<w;j++){
    const a=left+(right-left)*j/w, b=left+(right-left)*(j+1)/w;
    let peak=0;
    for(let k=Math.floor(a*100);k<Math.ceil(b*100)&&k<wave.length;k++)peak=Math.max(peak,wave[k]);
    const dh=peak/255*h*.48;
    ctx.fillStyle=a>=start&&a<end?'#ffdb9e':layer===1?'#82d4ce':layer===2?'#c7a0e7':'#d6ab77';
    ctx.fillRect(j,h/2-dh,1,Math.max(1,dh*2));
  }
}
function paint(){
  $('head').style.left=limited(100*(pos-left)/(right-left),0,100)+'%';
  seek.value=pos;seek.setAttribute('aria-valuetext',time(pos,1));
  $('clock').textContent=time(pos,1)+' / '+time(track.length);
}
function updateTime(){
  if(!pending){
    pos=audio.currentTime;
    if(looping && pos>=end-.008){jump(start)}
    else if(excerpt && pos>=end && !audio.seeking && !audio.paused){audio.pause();jump(end)}
    else if(pos>=end && end<track.length-.01 && !audio.seeking)follow();
    paint();
  }
}
function tick(){
  updateTime();
  if(!audio.paused)raf=requestAnimationFrame(tick);
}
audio.addEventListener('timeupdate',()=>{if(!audio.paused && document.hidden)updateTime()});
audio.addEventListener('play',()=>{$('go').innerHTML='<span aria-hidden="true">Ⅱ</span>';$('go').setAttribute('aria-label','Pause');cancelAnimationFrame(raf);raf=requestAnimationFrame(tick)});
audio.addEventListener('pause',()=>{$('go').innerHTML='<span aria-hidden="true">▶</span>';$('go').setAttribute('aria-label','Play');cancelAnimationFrame(raf)});
audio.addEventListener('ended',()=>{if(looping){jump(start);play()}else{pos=track.length;paint()}});
audio.addEventListener('error',()=>{$('alert').textContent='The audio file could not be read. Keep the Media directory beside this page.'});
$('go').onclick=()=>audio.paused?play():audio.pause();
$('back').onclick=()=>jump(pos-5,true);$('ahead').onclick=()=>jump(pos+5,true);
$('loop').onclick=()=>{looping=!looping;view()};
$('zoom').onclick=()=>{zoom=!zoom;view()};
[...$('layers').children].forEach((b,i)=>b.onclick=()=>{if(i!==layer)source(i,!audio.paused)});
seek.oninput=()=>jump(+seek.value,true);
seek.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();jump(pos+(e.key==='ArrowLeft'?-1:1)*(e.shiftKey?5:1),true)}};
seek.onpointermove=e=>{
  const r=seek.getBoundingClientRect(), x=limited((e.clientX-r.left)/r.width,0,1);
  const hover=$('hover'),out=hover.firstElementChild;
  hover.style.display='block';hover.style.left=x*100+'%';out.textContent=time(left+(right-left)*x,1);
  const g=$('gram').getBoundingClientRect();
  if(e.clientY>=g.top)out.textContent+=' · '+Math.round(45*(16000/45)**(1-(e.clientY-g.top)/g.height))+' Hz';
  out.style.transform='translateX('+(limited(x*r.width,Math.min(out.offsetWidth/2,r.width/2),r.width-out.offsetWidth/2)-x*r.width-out.offsetWidth/2)+'px)';
};
seek.onpointerleave=()=>$('hover').style.display='none';
window.addEventListener('resize',view);
document.addEventListener('keydown',e=>{if(e.code==='Space' && e.target===document.body){e.preventDefault();$('go').click()}});
function path(values,getx,gety,color,width=1.3){
  return '<path stroke="'+color+'" stroke-width="'+width+'" d="'+values.map((v,i)=>(i?'L':'M')+getx(i).toFixed(2)+','+gety(v).toFixed(2)).join('')+'"/>';
}
function label(x,y,str){return '<text x="'+x+'" y="'+y+'">'+str+'</text>'}
function line(x,y,x2,y2){return '<line x1="'+x+'" x2="'+x2+'" y1="'+y+'" y2="'+y2+'" stroke="#38414d"/>'}
function chart(){
  const gold='#ffce88',aqua='#88d5d2';
  let svg='<svg viewBox="0 0 490 190" role="img" aria-label="',caption;
  if(index<2){
    const len=index===0?5:15;
    svg+='Pitch deviations during three sung words">'+label(12,19,'B♭4  ·  pitch deviation in cents')+label(382,19,'±100 cents');
    track.holds.forEach((h,i)=>{
      const y=49+i*46;
      svg+=label(12,y+4,song.words[i])+line(66,y,474,y)+path(h.values,j=>66+408*(.05+j*.02)/len,v=>y-v*.2,i===1?aqua:gold);
    });
    for(let k=0;k<=5;k++)svg+=label(62+80*k,181,k*len/5+(k===5?' s':''));
    caption='Each trace begins inside the held vowel. The center line is B♭4. A semitone is 100 cents. Time runs from the start of each excerpted hold.';
  }else{
    svg+='Vocal and backing level over the final transition">'+label(12,19,'RMS · dBFS')+'<text x="244" y="19" style="fill:'+gold+'">━ Vocals</text><text x="352" y="19" style="fill:'+aqua+'">━ Backing</text>';
    const y=v=>30+(limited(-v,5,65)-5)*2.12,x=j=>49+(j+.2)*422/31;
    for(let k=10;k<66;k+=10)svg+=label(9,y(-k)+4,'−'+k)+line(49,y(-k),476,y(-k));
    for(let k=0;k<=30;k+=5)svg+=label(x(k)-12,181,time(235+k));
    svg+=line(x(15.7),28,x(15.7),157)+path(track.levels.b,i=>x(i/10),y,aqua,1.6)+path(track.levels.v,i=>x(i/10),y,gold,1.6);
    caption='Estimated layers in 0.4-second windows. The vertical line marks the beat at 4:10.7. The lower edge represents −65 dBFS or less.';
  }
  return '<figure>'+svg+'</svg><figcaption>'+caption+'</figcaption></figure>';
}
function prose(str){return '<p>'+str+'</p>'}
function sheet(){
  const el=$('sheet');
  for(const part of track.sheet.split(/(\[[^\]]*\]|\([^)]*\))/g)){
    if(part.startsWith('[')||part.startsWith('(')){
      const tag=document.createElement(part[0]==='['?'span':'mark');tag.textContent=part;el.append(tag);
    }else el.append(document.createTextNode(part));
  }
}
function showTab(n){
  tab=n;group('tabs',n);const body=$('content');
  if(tab===0){
    body.innerHTML='<h2>'+song.heading+'</h2><p class="lead">'+song.intro+'</p><h3>'+song.finding+'</h3>'+prose(song.reading)+
      '<div class="phrase">'+song.words.map((w,i)=>'<button><span>▶</span>'+w+' · '+time(Math.floor(song.phrase[i][0]))+'</button>').join('')+'</div>'+chart()+prose(song.graph)+prose(song.detail)+
      '<h3>From prompt to performance</h3>'+prose(song.prompt)+'<button class="linkbutton" id="feature"><span>▶</span>'+time(song.feature[0])+' · '+song.feature[2]+'</button>'+
      '<div class="lesson"><div class="eyebrow">A writing experiment</div>'+prose(song.action)+'</div><button class="linkbutton" id="toMap">Explore all '+song.cues.length+' passages →</button>';
    body.querySelectorAll('.phrase button').forEach((b,i)=>b.onclick=()=>audition(...song.phrase[i],song.words[i]));
    $('feature').onclick=()=>audition(...song.feature);$('toMap').onclick=()=>openTab(1);
  }else if(tab===1){
    body.innerHTML='<h2>Song map</h2><p class="minor">Select a passage to play from there. Loop repeats the highlighted passage. Zoom expands it across both plots.</p>'+
      song.cues.map(([a,b,c],i)=>'<button class="cue" aria-current="'+(start===a&&focused===b)+'"><time>'+time(Math.floor(a))+'</time><span><b>'+b+'</b><span class="desc">'+c+'</span></span></button>').join('');
    body.querySelectorAll('.cue').forEach((b,i)=>b.onclick=()=>{setCue(i);jump(start);play();playerView()});
  }else{
    body.innerHTML='<h2>Prompt &amp; lyrics</h2><p class="minor"><a rel="noopener noreferrer" target="_blank" href="'+track.url+'">'+song.title+' ↗</a><br>'+song.date+' · Suno</p><div class="eyebrow">Styles as displayed</div><p class="stylewords">'+song.styles+'</p>'+prose(song.source)+
    (song.sample?'<p><a target="_blank" rel="noopener noreferrer" href="'+song.sample[1]+'">Sample · '+song.sample[0]+' ↗</a></p>':'')+
    '<h3>What changed in the take</h3>'+prose(song.prompt)+'<button class="linkbutton" id="feature"><span>▶</span>'+time(song.feature[0])+' · '+song.feature[2]+'</button><h3>Original lyric sheet</h3><p class="minor">Brackets are shown in teal and parentheses in gold. This is the supplied text, including cues and any words omitted in the recording.</p><div id="sheet"></div>';
    $('feature').onclick=()=>audition(...song.feature);sheet();
  }
}
function openTab(i){const scrolled=$('read').getBoundingClientRect().top<0;showTab(i);if(scrolled)$('read').scrollIntoView({block:'start'})}
for(const hz of [10000,2000,500,100]){
  $('freq').insertAdjacentHTML('beforeend','<span style="top:'+100*Math.log(16000/hz)/Math.log(16000/45)+'%">'+(hz>999?hz/1000+'k':hz)+' Hz</span>');
}
notes.forEach((s,i)=>{
  const t=tracks[i],b=document.createElement('button');
  b.innerHTML='<img alt="" src="Media/'+i+'.jpg"><span>'+s.name+'<small>0'+(i+1)+' &nbsp;·&nbsp; '+time(t.length)+' &nbsp;·&nbsp; '+t.bpm+' BPM</small></span>';
  b.onclick=()=>{if(i!==index)choose(i)};$('songs').append(b);
  const [sec,level]=t.loudest;
  $('rows').insertAdjacentHTML('beforeend','<tr><td>'+s.short+'</td><td>'+duration(t)+'</td><td>'+t.bpm+'</td><td>'+neg(t.integrated)+'</td><td>'+t.lra+'</td><td>'+neg(t.tp)+'</td><td>'+neg(t.sideDb)+'</td><td>'+time(sec-3,1)+'–'+time(sec,1)+' · '+neg(level)+'</td></tr>');
});
[...$('tabs').children].forEach((b,j)=>b.onclick=()=>openTab(j));
document.querySelectorAll('[data-tune]').forEach((b,i)=>b.onclick=()=>{
  choose(i);$('songs').scrollIntoView({block:'start'});
  audition(...[[40,60,'Answering vowels'],[85.7,95.3,'The choir reads the direction'],[70,85.7,'First drop']][i]);
});
function fromHash(){return notes.findIndex(s=>'#'+s.id===location.hash)}
window.addEventListener('hashchange',()=>{const i=fromHash();if(i>=0){choose(i,false);$('songs').scrollIntoView()}});
choose(Math.max(0,fromHash()),false);
