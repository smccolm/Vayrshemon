'use strict';
const el=id=>document.getElementById(id), audio=el('a'), songs=study.songs;
const ink=['#f0bf78','#78dbce'], layers=['mix','v','b'], types=['Full mix','Estimated voices','Estimated backing'];
const words=['Phrase recognizable','Changed or merged','Unconfirmed'];
const clip=(x,b,e)=>Math.min(e,Math.max(b,x));
function tm(t){t=Math.floor(t+1e-6);return Math.floor(t/60)+':'+String(t%60).padStart(2,'0')}
function esc(s){return String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')}
const pts=landmarks.map(x=>x[1]).concat([songs.map(s=>s.length)]);
function align(from,t){
  const j=pts.findIndex(z=>z[from]>t);
  if(j<0)return songs[1-from].length;
  if(j===0)return 0;
  const a=pts[j-1],b=pts[j];
  return a[1-from]+(t-a[from])/(b[from]-a[from])*(b[1-from]-a[1-from]);
}
const buttons=id=>Array.from(el(id).querySelectorAll('button'));
function press(id,state){el(id).setAttribute('aria-pressed',String(state))}
function mark(id,i){buttons(id).forEach((b,k)=>b.setAttribute('aria-pressed',String(i===k)))}
let take=0,layer=0,tab=0,speed=1,loop=false,zoom=false,range=null;
let pending=null,src='',left=0,right=0,activeCue=-1,raf=0,peaks=null,atEnd=false,dragging=false;
function len(){return songs[take].length}
function pos(){return pending===null?clip(audio.currentTime||0,0,len()):pending}
function draw(t){
  const w=el('wave'),W=w.width=Math.max(1,Math.round(w.clientWidth*window.devicePixelRatio)),H=w.height=Math.max(1,Math.round(w.clientHeight*window.devicePixelRatio));
  const size=zoom?22:len();
  left=clip(t-size*.4,0,len()-size);right=left+size;
  el('spec').style.width=(len()*100/size)+'%';el('spec').style.left=(-100*left/size)+'%';
  const ctx=w.getContext('2d');
  ctx.fillStyle=ink[take];
  for(let x=0;x<W;x++){
    let p=0;
    const a=Math.floor(100*(left+x*size/W)),b=Math.min(peaks.length,Math.ceil(100*(left+(x+1)*size/W)));
    for(let k=a;k<b;k++)p=Math.max(p,peaks[k]);
    let h=Math.max(1,H*p/255);
    ctx.fillRect(x,(H-h)/2,1,h);
  }
  el('scale').innerHTML=Array.from({length:6},(_,j)=>'<span style="left:'+j*20+'%">'+tm(left+j*size/5)+'</span>').join('');
  el('seek').min=left; el('seek').max=right;
  const sh=el('shade');
  sh.hidden=!range||range[0]>=right||range[1]<=left;
  if(!sh.hidden){
    sh.style.left=(100*Math.max(0,range[0]-left)/size)+'%';
    sh.style.width=(100*(Math.min(right,range[1])-Math.max(left,range[0]))/size)+'%';
  }
}
function frame(){
  const t=pos();
  if(!dragging&&(t<left||t>right||(zoom&&t>right-.06&&right<len()-.01)))draw(t);
  el('needle').style.left=clip((t-left)*100/(right-left),0,99.93)+'%';
  el('clock').textContent=tm(t)+' / '+tm(len());
  el('seek').value=t;el('seek').setAttribute('aria-valuetext',tm(t));
  const c=commentary[take],j=Math.max(0,c.findLastIndex(row=>row[0]<=t));
  if(j!==activeCue){
    activeCue=j;
    el('now').innerHTML='<time>'+tm(c[j][0])+'</time><span>'+esc(c[j][1])+'</span>';
    if(tab===1)buttons('content').forEach((b,k)=>b.setAttribute('aria-current',String(k===j)));
  }
}
function start(){
  el('problem').textContent='';
  audio.playbackRate=speed;
  audio.play().catch(e=>{if(e.name!=='AbortError')el('problem').textContent='Press Play to resume. Check that the Media folder is beside this page.'});
}
function seek(t){
  t=clip(t,0,len());
  if(audio.readyState>=1){pending=null;audio.currentTime=t}
  else pending=t;
  frame();
}
function choose(i,l,t,play,r=null){
  const changed=take!==i;
  take=i;layer=l;range=r;atEnd=!!(r&&t>=r[1]-.001);
  const name='Media/'+i+layers[l];
  if(src!==name){
    src=name;
    audio.pause();pending=clip(t,0,len());
    audio.src=src+'.mp3';
    audio.load();
    el('spec').src=src+'.png';
    el('suno').href=songs[i].url;
    el('label').textContent=types[l]+'  ·  '+(l?'44.1':'48')+' kHz';
    peaks=Uint8Array.from(atob(songs[i].waves[l]),x=>x.charCodeAt(0));
    document.body.classList.toggle('second',i===1);
    mark('takes',i);mark('layer',l);
  }else{if(!play)audio.pause();seek(t)}
  if(changed&&tab===1)render();
  activeCue=-1;
  draw(t);frame();
  if(play)start();
}
function jump(t){
  range=null;atEnd=false;seek(t);draw(pos());frame();
}
function tick(){
  cancelAnimationFrame(raf);
  if(!audio.paused&&pending===null&&range&&pos()>=range[1]){
    if(loop)seek(range[0]);
    else{audio.pause();atEnd=true;seek(range[1])}
  }
  frame();
  if(!audio.paused)raf=requestAnimationFrame(tick);
}
function playing(){
  el('toggle').textContent=audio.paused?'▶':'Ⅱ';
  el('toggle').setAttribute('aria-label',audio.paused?'Play':'Pause');
  if(!audio.paused)tick();
}
audio.onloadedmetadata=()=>{audio.playbackRate=speed;if(pending!==null)seek(pending);frame()};
audio.onerror=()=>{el('problem').textContent='Unable to open '+src+'.mp3. Keep the Media folder beside this page.'};
audio.onplay=audio.onpause=playing;
audio.ontimeupdate=()=>{if(!audio.paused)tick();else frame()};
audio.onended=()=>{atEnd=true;if(loop){atEnd=false;seek(range?range[0]:0);start()}};
el('toggle').onclick=()=>{
  if(!audio.paused){audio.pause();return}
  if(atEnd||pos()>=len()-.01){seek(range?range[0]:0);atEnd=false}
  start();
};
buttons('takes').forEach((b,i)=>b.onclick=()=>{
  if(take===i)return;
  const map=t=>align(take,t);
  choose(i,layer,map(pos()),!audio.paused,range&&range.map(map));
});
buttons('layer').forEach((b,l)=>b.onclick=()=>{if(layer!==l)choose(take,l,pos(),!audio.paused,range)});
el('prev').onclick=()=>jump(pos()-5);el('next').onclick=()=>jump(pos()+5);
el('rate').onclick=()=>{
  speed=speed===1 ? .78 : 1; audio.playbackRate=speed;
  el('rate').textContent=speed+'×';press('rate',speed!==1);
};
el('loop').onclick=()=>{loop=!loop;press('loop',loop)};
el('zoom').onclick=()=>{zoom=!zoom;press('zoom',zoom);draw(pos());frame()};
el('seek').onpointerdown=()=>dragging=true;
window.addEventListener('pointerup',()=>dragging=false);
el('seek').oninput=e=>{
  const t=Number(e.target.value);
  range=null;atEnd=false;el('shade').hidden=true;seek(t);
};
el('seek').onpointermove=e=>{
  const bubble=el('bubble'),rect=e.target.getBoundingClientRect(),f=clip((e.clientX-rect.left)/rect.width,0,1);
  bubble.textContent=tm(left+f*(right-left));
  bubble.style.display='block';bubble.style.left=clip(f*rect.width-20,0,rect.width-42)+'px';
};
el('seek').onpointerleave=()=>el('bubble').style.display='none';
window.addEventListener('resize',()=>{draw(pos());frame()});
document.addEventListener('keydown',e=>{
  if(e.code==='Space'&&e.target===document.body){e.preventDefault();el('toggle').click()}
});
el('hz').innerHTML=[10000,1000,100].map(h=>'<span style="top:'+(100*Math.log(16000/h)/Math.log(16000/45))+'%">'+(h<1000?h+' Hz':h/1000+' kHz')+'</span>').join('');
function btn(i,l,a,b,label,classes='',title=''){
  return '<button class="'+classes+'" data-audio="'+[i,l,a,b].join(',')+'" title="'+esc(title)+'">'+label+'</button>';
}
function contrasts(){
  return '<h2>Listen in pairs</h2><p>Play I, then II. Each button selects the most revealing layer and stops at the end of the passage. Loop repeats the selection. Seek anywhere to return to the full song.</p>'+
    pairs.map(([title,times,channel,why])=>'<div class="pair"><div><b>'+esc(title)+'</b><p>'+esc(why)+'</p></div>'+
      times.map(([a,b],i)=>btn(i,layers.indexOf(channel),a,b,'▶ '+songs[i].roman+'<small>'+tm(a)+'</small>','',types[layers.indexOf(channel)])).join('')+'</div>').join('')+
      '<h3>Listen away from the desk</h3><p class="minor">Each file plays I followed by II, with a brief silence between the two.</p>'+
      study.reels.map(x=>'<p><a href="'+encodeURIComponent(x.file)+'" download>'+esc(x.file.replace('.mp3',''))+'</a> <small> · '+Math.round(x.length)+' s</small></p>').join('');
}
function songmap(){
  return '<h2>Take '+songs[take].roman+' from the first sound</h2><p>Choose a moment to play through from there in the current layer. Switch takes to change the map.</p>'+
    commentary[take].map(([t,title,note])=>btn(take,layer,t,'','<time>'+tm(t)+'</time><span class="descr"><b>'+esc(title)+'</b>'+esc(note)+'</span>','cue')).join('');
}
function lines(){
  let n=0;
  return '<h2>What came through?</h2><p>Each button plays the voices around a written line. A time for an unconfirmed phrase marks its expected place. The colors describe the words, regardless of who sings them.</p>'+
    '<p class="minor"><span style="color:var(--aqua)">● Recognizable</span> &nbsp; <span style="color:var(--gold)">● Changed or merged</span> &nbsp; <span style="color:var(--rose)">● Unconfirmed</span></p>'+
    '<p class="minor">I could follow 51 lines in I and 53 in II, with another 21 altered or merged in each. I could not confirm 9 in I and 7 in II. A recognizable phrase can still contain unfamiliar pronunciations. The prompt tab gives the sound spelling used for generation.</p>'+
    study.score.map(section=>'<h3>'+esc(section.cue.slice(1,-1).replace(' | ',' · '))+'</h3>'+
      (section.rows.length?section.rows.map(r=>{
        n++;
        const obs=songs.map((s,i)=>variations[i][n]?'<small><strong>'+s.roman+'</strong> · '+esc(variations[i][n])+'</small>':'').join('');
        return '<div class="line"><div><b>'+esc(r.reading)+'</b><small>'+esc(r.meaning==='◇'?r.gloss:r.meaning)+'</small></div>'+
          songs.map((s,i)=>{
            const t=timings[i][n-1],k=readingState(i,n),a=Math.max(0,t-.5),b=Math.min(s.length,Math.max(t+3,(timings[i][n]||s.length)+.25));
            return btn(i,1,a,b,s.roman+' '+tm(t),'s'+k,words[k]);
          }).join('')+(obs?'<div class="observations">'+obs+'</div>':'')+'</div>';
      }).join(''):'<p class="minor">Instrumental passage</p>')).join('');
}
function svg(w,h,alt,content){return '<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+esc(alt)+'">'+content+'</svg>'}
function label(x,y,s,anchor='middle'){return '<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+esc(s)+'</text>'}
function line(x,y,X,Y){return '<path stroke="#33505b" d="M'+x+' '+y+'L'+X+' '+Y+'"/>'}
function path(points,color){return '<path d="M'+points.map(v=>v.join(' ')).join('L')+'" stroke="'+color+'" stroke-linejoin="round" stroke-width="2"/>'}
function box(x,y,w,h,color,opacity){return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+color+'" opacity="'+opacity+'"/>'}
function pitch(){
  return '<h2>How a note opens up</h2><p>In I, listen for the straight onset and the regular undulation just before release. In II, listen through the harmony for the narrower, brighter upper voice.</p>'+
    '<p class="minor">The vertical scale is in cents relative to the named pitch. One semitone is 100 cents. Each curve follows a strong upper harmonic in a narrow band. Harmony and separation artifacts can affect it. The shaded spans compare the central 80% of the pitch readings in the first and last 0.8 seconds.</p>'+
    '<p>Listen to the last syllable of <em>merjongun</em> first. The late motion runs about seven cycles per second. I measured the same change in the original mix, with the accompaniment still present.</p>'+
    songs.map((s,i)=>s.partials.map(p=>{
      const z=p.deviations_cents,x=j=>56+j*428/(z.length-1),y=c=>84-c;
      const w=x(80)-x(0);
      const content=box(56,14,w,140,ink[i],.1)+box(484-w,14,w,140,ink[i],.1)+
        [-50,0,50].map(c=>label(46,y(c)+5,(c>0?'+':'')+c,'end')+line(56,y(c),484,y(c))).join('')+
        path(z.map((c,k)=>[x(k),y(c)]),ink[i])+label(56,177,'Onset of sample','start')+label(484,177,'+'+((z.length-1)*p.step_s).toFixed(1)+' s','end');
      return '<h3>'+s.roman+' · '+esc(p.focus)+'</h3>'+btn(i,1,p.start-1.7,p.end+1.1,'▶ Hear the phrase · '+tm(p.start),'playclip')+
        svg(510,190,p.focus+' harmonic contour',content)+'<p>Pitch spread goes from <strong>'+p.first_800ms_cents+'</strong> to <strong>'+p.last_800ms_cents+' cents</strong>.</p>';
    }).join('')).join('')+'<p class="minor">The time on each button locates the measured vowel. Playback starts a little earlier for context.</p>';
}
function promptCopy(){
  return '<h2>Three records of the words</h2><p>The submitted copy respells some vowels to guide the singer. Each downloaded file also carries its own lyric text. Compare any apparent omission with the audio in the 81 lines tab.</p><h3>Submitted style</h3><p>'+esc(study.style)+'</p>'+
    [study.request,...songs.map(s=>s.sheet)].map((v,i)=>'<details'+(!i?' open':'')+'><summary>'+['Submitted lyrics and directions','Take I · embedded lyrics','Take II · embedded lyrics'][i]+'</summary><pre>'+esc(v)+'</pre></details>').join('');
}
function render(){
  el('content').innerHTML=[contrasts,songmap,lines,pitch,promptCopy][tab]();
  mark('tabs',tab);activeCue=-1;
}
buttons('tabs').forEach((b,i)=>b.onclick=()=>{
  if(el('read').getBoundingClientRect().top<0)el('read').scrollIntoView({block:'start'});
  tab=i;render();frame();
});
el('content').onclick=e=>{
  const b=e.target.closest('button[data-audio]');
  if(!b)return;
  const [i,l,a,end]=b.dataset.audio.split(',').map(Number);
  choose(i,tab===1?layer:l,a,true,end?[a,end]:null);
};
function figures(){
  const x=t=>75+t*790/335;
  const grid=h=>[0,60,120,180,240,300].map(t=>line(x(t),12,x(t),h)+label(x(t),h+19,tm(t))).join('');
  let a='',b='';
  songs.forEach((s,i)=>{
    const y=22+48*i,t=[0,i?35.57:46.85,...s.hookAnchors,s.length];
    a+=label(48,y+21,s.roman,'end');
    for(let k=0;k<5;k++){
      const x1=x(t[k]),x2=x(t[k+1]);
      a+=box(x1,y,x2-x1-2,32,ink[i],k<2?.11:.22+(k-2)*.065)+
        label((x1+x2)/2,y+21,['Opening','Verse','Title 1','Title 2','Title 3'][k]);
    }
    b+=box(617+i*112,13,19,3,ink[i],1)+label(645+i*112,19,'Take '+s.roman,'start');
  });
  el('structure').innerHTML=svg(900,147,'Time to the first verse and each title, by take',grid(114)+a);
  const y=t=>174-(t-131)*17;
  b+=grid(179)+[132,134,136,138].map(v=>label(55,y(v)+4,v,'end')+line(75,y(v),865,y(v))).join('')+label(20,20,'BPM','start');
  b+=songs.map((s,i)=>path(s.time_and_BPM.map(([t,f])=>[x(t),y(f)]),ink[i])).join('');
  el('tempo').innerHTML=svg(900,208,'Estimated beats per minute for both performances',b);
}
figures();render();choose(0,0,0,false);
