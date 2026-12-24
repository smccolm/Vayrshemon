'use strict';
const $=id=>document.getElementById(id), film=$('film'), voice=$('voice'), frame=$('frame'), room=$('room');
const between=(x,a,b)=>Math.max(a,Math.min(x,b));
const time=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
const pressed=(id,on)=>$(id).setAttribute('aria-pressed',String(!!on));
const collection=[{album,takes},...catalog];
let activeAlbum=album,versions=takes,buttons=[];
let which=0,song=versions[0],speed=1,solo=false,current=-1,seq=0,repeat=null,focusLine=null,idle=0;
let pending=null,playOnLoad=false;

// All views use the movie clock, including irregular pickups and the silent film tail.
const make=(tag,text='')=>{const node=document.createElement(tag);node.textContent=text;return node};
const setText=(id,text)=>{if($(id).textContent!==text)$(id).textContent=text};
function at(list,t,read=x=>x){
  let a=0,b=list.length;
  while(a<b){const j=(a+b)>>1;if(read(list[j])<=t)a=j+1;else b=j}
  return a-1;
}
const wordText=w=>w.cols[1],starts=r=>r.a;
const clean=str=>str.normalize('NFD').replace(/\p{M}/gu,'').replace(/[’']/g,'').toLowerCase().trim();
const pct=f=>100*f+'%';
let mode='Film',following=true,lines=[],wordButtons=new Map(),lastRow=null;
let system=null,barIndex=-1,lastBeat=-1;
function follow(on){
  following=on;pressed('follow',on);
  if(on){
    $('query').value='';filterRows();
    if(lastRow)centerRow(lastRow);
  }
}
function centerRow(row){
  const box=$('textRows'),line=lines[row.index];
  box.scrollTop=line.offsetTop-box.offsetTop-(box.clientHeight-line.offsetHeight)/2;
}
function filterRows(){
  const term=clean($('query').value);let count=0;
  lines.forEach((node,k)=>{
    node.hidden=!song.rows[k].search.includes(term);
    if(!node.hidden)count++;
  });
  setText('matches',count+(count===1?' line':' lines'));
  if(term)$('textRows').scrollTop=0;
}
function playWord(row,w,looping){
  clearLoop();focusLine=row;if(looping)loopRange(row);
  seek(looping?repeat.start:w.a-.1);start();
}
function buildLyrics(){
  clearWords();wordButtons.clear();
  setText('language',activeAlbum.language);
  lines=song.rows.map((row,index)=>{
    row.index=index;const line=make('div');line.className='line columns';
    const search=[];
    for(let c=0;c<4;c++){
      const span=make('span'),words=[...row.words],texts=[];
      if(c===3)words.sort((a,b)=>a.order-b.order);
      let previous;
      for(const w of words){
        const str=w.cols[c];
        if(!w.shared?.includes(c)||previous?.textContent!==str){
          const item=make('button',str);texts.push(str);
          item.title=time(w.a)+' · '+wordText(w);
          item.onclick=e=>playWord(row,w,e.shiftKey||!!repeat);
          if(previous)span.append(c===2?' · ':' ');
          span.append(item);previous=item;
        }
        if(!wordButtons.has(w))wordButtons.set(w,[]);
        wordButtons.get(w).push(previous);
      }
      search.push(texts.join(' '));line.append(span);
    }
    row.search=clean(search.join('\n'));return line;
  });
  $('textRows').replaceChildren(...lines);
  $('comparison').hidden=true;follow(true);
}
let activeRows=[],activeWords=[];
function clearWords(){
  for(const word of activeWords)for(const b of wordButtons.get(word)||[]){b.classList.remove('live');b.classList.remove('response')}
  for(const row of activeRows)lines[row.index].classList.remove('current');
  activeRows=[];activeWords=[];lastRow=null;
}
function updateWords(t){
  // Overlapping responses in a choir belong to independent lyric rows.
  const rows=song.rows.filter(r=>r.a<=t&&t<r.b);
  const words=rows.map(row=>row.words[at(row.words,t,starts)]).filter(w=>w&&t<w.b);
  if(rows.length===activeRows.length&&words.length===activeWords.length&&
     rows.every((r,i)=>r===activeRows[i])&&words.every((w,i)=>w===activeWords[i]))return;
  const row=rows.at(-1),changed=row!==lastRow;
  clearWords();activeRows=rows;activeWords=words;lastRow=row;
  for(const r of rows)lines[r.index].classList.add('current');
  words.forEach((word,i)=>{for(const b of wordButtons.get(word)){
    b.classList.add('live');b.classList.toggle('response',i>0)
  }});
  if(!row)$('comparison').hidden=true;
  if(row&&changed){
    const original=row.submitted;
    const show=original&&clean(original)!==clean(row.words.map(wordText).join(' '));
    $('comparison').hidden=!show;
    if(show)$('comparison').replaceChildren(make('b','Submitted'),original);
    if(following&&mode==='Lyrics')centerRow(row);
  }
  if(mode==='Score')$('singing').replaceChildren(...rows.map(r=>{
    const line=make('span');
    for(const w of r.words)line.append(words.includes(w)?make('mark',wordText(w)):wordText(w),' ');
    return line;
  }));
}
$('query').oninput=()=>{follow(false);filterRows()};
$('follow').onclick=()=>follow(!following);
$('textRows').onwheel=$('textRows').ontouchstart=()=>follow(false);

function barAt(t){
  const m=song.score;
  return between(at(m.bars,t),0,m.counts.length-1);
}
function jumpBar(n,looping=false){
  const m=song.score;
  n=between(n,0,m.counts.length-1);
  clearLoop();
  if(looping){
    repeat={start:m.bars[n],end:m.bars[n+1],bar:n};
    $('loop').textContent='Loop bar';pressed('loop',true);pressed('loopBar',true);
  }
  seek(m.bars[n]);start();
}
function showSystem(line){
  system=line;
  $('staff').style.setProperty('--ratio',String(line.width/line.height));
  $('notes').src=line.src;
  const next=song.score.lines[song.score.lines.indexOf(line)+1];
  if(next)preload.src=next.src;
  const buttons=line.x.slice(0,-1).map((x,j)=>{
    const n=line.first+j,button=make('button');
    button.title='Bar '+(n+1)+' · '+time(song.score.bars[n]);
    button.setAttribute('aria-label',button.title);
    Object.assign(button.style,{left:pct(x),width:pct(line.x[j+1]-x)});
    button.onclick=e=>jumpBar(n,e.shiftKey||repeat?.bar!==undefined);
    return button;
  });
  $('barTargets').replaceChildren(...buttons);
}
const preload=make('img');
function updateScore(t){
  const m=song.score,n=barAt(t),count=m.counts[n],tail=t>=m.bars.at(-1);
  if(n!==barIndex){
    barIndex=n;
    const line=m.lines[at(m.lines,n,q=>q.first)],j=n-line.first;
    if(system!==line)showSystem(line);
    const l=line.x[j],r=line.x[j+1];
    Object.assign($('measure').style,{left:pct(l),width:pct(r-l),top:pct(line.y[0]),height:pct(line.y[1]-line.y[0])});
    const music=$('music');
    if(music.scrollWidth>music.clientWidth)music.scrollLeft=music.scrollWidth*(l+r)/2-music.clientWidth/2;
    $('bar').selectedIndex=n;
    $('pulse').replaceChildren(...Array.from({length:count},()=>make('i')));
    lastBeat=-1;
  }
  $('measure').hidden=tail;
  const beat=tail?-2:at(m.beats,t)-at(m.beats,m.bars[n]+.001);
  if(beat!==lastBeat){
    Array.from($('pulse').children).forEach((p,j)=>p.classList.toggle('on',j===beat));lastBeat=beat;
  }
  const note=m.notes[at(m.notes,t,q=>q[0])],chord=m.chords[at(m.chords,t,q=>q[0])];
  setText('pitch','Lead '+(note&&t<note[1]&&!tail?note[2]:'—'));
  setText('chord','Chord '+(!tail&&chord?chord[1]:'—'));
  setText('tempo',tail?'':Math.round(60*count/(m.bars[n+1]-m.bars[n]))+' BPM');
}
$('bar').onchange=()=>jumpBar($('bar').selectedIndex,repeat?.bar!==undefined);
$('prevBar').onclick=()=>jumpBar(barAt(position())-1,repeat?.bar!==undefined);
$('nextBar').onclick=()=>jumpBar(barAt(position())+1,repeat?.bar!==undefined);
$('loopBar').onclick=()=>repeat?.bar!==undefined?clearLoop():jumpBar(barAt(position()),true);
function view(next){
  mode=next==='Score'&&!song.score?'Film':next;
  for(const key of ['Film','Lyrics','Score'])pressed('show'+key,key===mode);
  room.classList.toggle('reading',mode!=='Film');
  $('lyricsPane').hidden=mode!=='Lyrics';$('scorePane').hidden=mode!=='Score';
  $('hint').textContent={
    Film:'Click a word to hear it. Shift-click to loop its line. Seek on the waveform or spectrum.',
    Lyrics:'Find a line in any column. Shift-click a word to loop its line.',
    Score:'Click a bar to play it. Shift-click to repeat it. The dots follow the beat.'
  }[mode];
  hideHover();showControls();
  if(mode!=='Film'){
    $('singing').replaceChildren();barIndex=-1;
    clearWords();
    updateWords(position());if(mode==='Score')updateScore(position());
  }
}
for(const key of ['Film','Lyrics','Score'])$('show'+key).onclick=()=>view(key);
for(const pane of [$('scorePane'),$('lyricsPane')]){
  pane.onclick=pane.onpointermove=e=>{e.stopPropagation();hideHover()};
}

function link(id,path){
  $(id).hidden=!path;
  if(path)$(id).href=path;else $(id).removeAttribute('href');
}
function drawer(review){
  $('downloads').hidden=review;$('review').hidden=!review;
  $('drawerTitle').textContent=song.title+'  ·  '+(review?'Listening notes':'Files and card');
  $('drawer').showModal();$('drawer').scrollTop=0;
}
$('study').onclick=()=>drawer(true);$('files').onclick=()=>drawer(false);
$('closeDrawer').onclick=()=>$('drawer').close();
let comparison=null;
function cancelPair(){
  comparison=null;$('stopCompare').hidden=true;$('hint').hidden=false;
}
function compare(pair,i=0){
  clearLoop();
  if(i===pair.ranges.length){film.pause();return}
  const [a,end]=pair.ranges[i];
  if(i!==which)switchTake(i,false,a);
  else seek(a);
  setLayer(pair.layer);
  comparison={pair,i,end};
  $('stopCompare').hidden=false;$('hint').hidden=true;
  $('stopCompare').textContent='Stop comparison  ·  '+song.roman+'  ·  '+pair.name;
  start();
}
$('stopCompare').onclick=()=>{cancelPair();film.pause()};
function listeningList(id,items){
  $(id+'Panel').hidden=!items.length;
  $(id).replaceChildren(...items.map(([title,note,fn])=>{
    const b=make('button');b.append(make('strong',title),note);
    b.onclick=()=>{$('drawer').close();fn()};return b;
  }));
}
function buildDetails(){
  const f=song.files,m=song.measurements;
  for(const id of ['movie','sheet','subs','card','score','vocals','midi','expression','xml'])link(id,f[id]);
  link('voiceFile',f.voice);link('backingFile',f.backing);link('rehearsalFile',f.rehearsal);link('imageLink',f.card);
  $('coverImage').src=f.card;link('record',activeAlbum.notes);link('bundle',activeAlbum.bundle);
  const stats=[time(song.length),song.rows.length+' lines',song.rows.reduce((n,r)=>n+r.words.length,0)+' sung cues'];
  if(m)stats.push(m.integrated+' LUFS',m.lra+' LU range',m.tp+' dBTP');
  $('facts').textContent=stats.join('   ·   ');
  $('hooks').replaceChildren(...(m?.hookAnchors||[]).map((t,j)=>{
    const b=make('button','Refrain '+(j+1)+' · '+time(t));
    b.onclick=()=>{$('drawer').close();go(t,true)};return b;
  }));
  for(const field of ['ideas','lessons'])listeningList(field,(activeAlbum[field]||[]).map(([title,times,note])=>[
    time(times[which])+'   '+title,note,()=>go(times[which],true)
  ]));
  listeningList('pairs',(activeAlbum.pairs||[]).map(p=>[
    p.name+'  ·  '+versions.map(s=>s.roman).join(' → ')+'  ·  '+({mix:'Mix',voice:'Voices',backing:'Backing'})[p.layer],
    p.listen,()=>compare(p)
  ]));
  listeningList('moments',(song.commentary||[]).map(([t,title,note])=>[time(t)+'   '+title,note,()=>go(t,true)]));
  const variants=[];
  for(const r of song.rows)for(const w of r.words)if(w.why){
    const b=make('button');
    b.append(make('strong',time(w.a)+'   '+wordText(w)+(w.nearest?' → '+w.nearest:'')),w.why);
    b.onclick=()=>{$('drawer').close();view('Lyrics');follow(true);playWord(r,w,false)};
    variants.push(b);
  }
  $('variantList').hidden=!variants.length;$('variations').replaceChildren(...variants);
  for(const [panel,id,text] of [['canonicalPanel','canonical',activeAlbum.canonical],['submittedPanel','submitted',activeAlbum.source],['embeddedPanel','embedded',song.embedded],['stylePanel','styleText',activeAlbum.style]]){
    $(panel).hidden=!text;$(id).textContent=text||'';
  }
}
function chooseSong(index){
  activeAlbum=collection[index].album;
  versions=collection[index].takes;
  $('songChoice').selectedIndex=index;
  buttons=versions.map((s,j)=>{
    const b=make('button',s.roman);b.title='Take '+s.roman;
    b.onclick=()=>switchTake(j);return b;
  });
  $('takeButtons').replaceChildren(...buttons);
  $('takeButtons').hidden=buttons.length<2;
  switchTake(0,true);
}
$('songChoice').replaceChildren(...collection.map(({album:a},j)=>
  new Option(a.title+(a.subtitle?' · '+a.subtitle:''),j)));
$('songChoice').hidden=collection.length===1;
$('songChoice').onchange=()=>chooseSong($('songChoice').selectedIndex);
function matchedMoment(next,sc,t){
  const row=song.rows[at(song.rows,t,starts)];
  if(!row?.key||t>=row.b||sc.page<0)return;
  const matches=s=>s.rows.filter(r=>r.key===row.key);
  const group=matches(song),other=matches(next);
  const nearby=other.filter(r=>next.scenes[sceneAt(next,r.a)].name===sc.name);
  const occurrence=group.filter(r=>song.scenes[sceneAt(song,r.a)].name===sc.name).indexOf(row);
  const dest=nearby[occurrence]??(group.length===other.length?other[group.indexOf(row)]:null);
  if(!dest)return;
  const idx=at(row.words,t,starts),word=row.words[idx],newWord=dest.words[idx];
  if(newWord&&row.words.length===dest.words.length&&t<word.b&&clean(wordText(word))===clean(wordText(newWord)))
    return newWord.a+(t-word.a)/(word.b-word.a)*(newWord.b-newWord.a);
  return dest.a+(t-row.a)/(row.b-row.a)*(dest.b-dest.a);
}
let layer='mix',audioToken=0;
function setLayer(next,force=false){
  if(next!=='mix'&&!song.files[next])next='mix';
  if(!force&&next===layer)return;
  audioToken++;voice.pause();layer=next;solo=next!=='mix';film.muted=solo;
  for(const key of ['mix','voice','backing','rehearsal']){
    const id=key==='voice'?'solo':key;
    $(id).hidden=key!=='mix'&&!song.files[key];pressed(id,key===next);
  }
  $('alert').textContent='';
  if(solo){voice.src=song.files[next];voice.load()}
}

function position(){return pending??film.currentTime}
function sceneAt(s,t){let j=0;while(j+1<s.scenes.length&&s.scenes[j+1].start<=t+.00001)j++;return j}
function tick(){
  if(pending!==null)return;
  const t=film.currentTime;
  const n=sceneAt(song,t);
  if(current!==n){current=n;$('section').selectedIndex=n;hideHover()}
  if(focusLine&&(t>focusLine.b+.3||t<focusLine.a-.35))focusLine=null;
  if(comparison&&t>=comparison.end-.009&&!film.paused){
    compare(comparison.pair,comparison.i+1);return;
  }
  if(repeat && t>=repeat.end-.009 && !film.paused){seek(repeat.start);return}
  if(mode!=='Film')updateWords(t);
  if(mode==='Score')updateScore(t);
  if(solo&&t>=song.length&&!voice.paused)voice.pause();
  if(solo&&t<song.length&&!film.seeking&&!voice.seeking&&voice.readyState>=2&&Math.abs(voice.currentTime-t)>.085)voice.currentTime=t;
}
let frameTask=0;
function watch(){
  cancelAnimationFrame(frameTask);
  tick();
  if(!film.paused)frameTask=requestAnimationFrame(watch);
}
function syncVoice(){
  if(pending!==null||!solo||film.paused||film.seeking||film.readyState<2||film.currentTime>=song.length){voice.pause();return}
  if(voice.readyState>0)voice.currentTime=film.currentTime;
  voice.playbackRate=speed;
  const id=audioToken;
  voice.play().catch(err=>{
    if(id!==audioToken||!solo||err.name==='AbortError')return;
    setLayer('mix');$('alert').textContent='This layer is unavailable. Playing the stereo mix.';
  });
}
function start(){
  $('alert').textContent='';
  if(pending!==null){playOnLoad=true;return}
  const id=seq;
  film.playbackRate=speed;
  film.play().catch(err=>{
    if(id===seq&&err.name!=='AbortError')$('alert').textContent='Press Play to start, or open the MP4 link below.';
  });
}
function toggle(){
  if(pending!==null){playOnLoad=!playOnLoad;return}
  if(film.paused){if(film.ended)seek(repeat?repeat.start:0);start()}else film.pause()
}
function seek(t){
  t=between(t,0,song.screenEnd-.015);
  if(pending!==null){pending=t;return}
  if(solo)voice.pause();
  film.currentTime=t;tick();
}
function clearLoop(){cancelPair();repeat=null;focusLine=null;pressed('loopBar',false);pressed('loop',false);$('loop').textContent='Loop'}
function loopRange(row){
  cancelPair();
  if(row){
    focusLine=row;
    repeat={start:Math.max(0,row.a-.12),end:Math.min(row.b+.14,song.length)};
    $('loop').textContent='Loop line';
  }else{
    const sc=song.scenes[sceneAt(song,position())];
    repeat={start:sc.start,end:sc.end};$('loop').textContent='Loop section'
  }
  pressed('loop',true);
}
function switchTake(i,initial=false,target=null){
  if(i===which&&!initial)return;
  const wasPlaying=!film.paused||playOnLoad;
  const next=versions[i],sc=song.scenes[sceneAt(song,position())];
  const same=next.scenes.find(q=>q.name===sc.name&&q.next===sc.next);
  let dest=0;
  if(!initial){
    if(same&&sc.end>sc.start)dest=same.start+(position()-sc.start)/(sc.end-sc.start)*(same.end-same.start);
    else{
      const following=song.scenes.filter(q=>q.start>=sc.end&&q.page>=0).map(q=>next.scenes.find(z=>z.name===q.name)).find(Boolean);
      dest=following?following.start:position()*next.length/song.length;
    }
  }
  if(!initial)dest=matchedMoment(next,sc,position())??dest;
  dest=between(target??dest,0,next.screenEnd-.015);
  seq++;film.pause();voice.pause();current=-1;which=i;song=next;
  pending=dest;playOnLoad=wasPlaying;
  clearLoop();hideHover();$('alert').textContent='';
  buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  $('showScore').hidden=!song.score;system=null;
  if(song.score){
    const m=song.score;
    $('bar').replaceChildren(...m.counts.map((_,j)=>new Option(String(j+1),j)));
    $('ofBars').textContent='of '+m.counts.length;
  }
  buildLyrics();buildDetails();view(mode);
  $('section').replaceChildren(...song.scenes.map((q,j)=>new Option(time(q.start)+'   '+q.name,j)));
  $('section').selectedIndex=sceneAt(song,dest);
  document.title=song.title+' · Song Engine';
  setLayer(layer,true);
  film.poster=song.files.card;film.src=song.movie;film.load();
}
function locate(x,y,t){
  if(x>=48&&x<=1872&&y>=78&&y<444)return{seek:(x-48)/1824*song.length};
  if(y<498||y>958)return null;
  const active=sceneAt(song,t);
  for(const sc of song.scenes.slice(Math.max(0,active-1),active+2)){
    if(sc.page<0)continue;
    const page=song.pages[sc.page];
    for(const [j,rid] of page.rows.entries()){
      const appear=sc.arrive?.[j]??(page.a<2.15?Math.max(0,(page.a-.6)/2):page.a-1.375),leave=sc.depart?.[j]??(sc.end+.775);
      if(t<appear||t>=leave)continue;
      const row=song.rows[rid];
      for(const word of row.words)for(const rect of word.boxes){
        if(x>=rect[0]&&x<=rect[2]&&y>=rect[1]&&y<=rect[3])return{rect,word,row};
      }
    }
  }
  return null;
}
function place(e){
  const r=film.getBoundingClientRect();
  let x=(e.clientX-r.left)/r.width*1920, y=(e.clientY-r.top)/r.height*1080;
  return mode!=='Film'&&y>=444?null:locate(x,y,position());
}
function hideHover(){$('hover').style.display='none';$('tip').style.display='none';frame.style.cursor='pointer'}
function showControls(){
  room.classList.remove('idle');clearTimeout(idle);
  if(mode==='Film'&&document.fullscreenElement&&!film.paused)idle=setTimeout(()=>{hideHover();room.classList.add('idle')},2700)
}
function hover(e){
  showControls();
  const loc=place(e);
  hideHover();if(!loc)return;
  if(loc.word){
    const [x,y,X,Y]=loc.rect;
    Object.assign($('hover').style,{display:'block',left:x/19.2+'%',top:y/10.8+'%',width:(X-x)/19.2+'%',height:(Y-y)/10.8+'%'});
  }else{
    frame.style.cursor='crosshair';
    $('tip').textContent=time(loc.seek);
    Object.assign($('tip').style,{display:'block',top:'10%',left:between((48+1824*loc.seek/song.length)/19.2,5,95)+'%'})
  }
}
function go(t,play=false){clearLoop();seek(t);if(play)start()}
frame.onpointermove=hover;frame.onpointerleave=hideHover;
frame.onclick=e=>{
  const loc=place(e);
  if(!loc){toggle();return}
  if(loc.word){
    playWord(loc.row,loc.word,e.shiftKey||!!repeat);
  }else go(loc.seek)
};
film.onloadedmetadata=()=>{
  if(pending===null)return;
  const t=pending;pending=null;film.playbackRate=speed;film.muted=solo;
  if(t>0)seek(t);else tick();
  if(playOnLoad){playOnLoad=false;start()}
};
voice.onloadedmetadata=()=>{if(solo)syncVoice()};
film.onplay=()=>{$('play').textContent='Pause';watch();showControls()};
film.onplaying=syncVoice;film.onwaiting=film.onseeking=()=>voice.pause();
film.onseeked=()=>{tick();syncVoice()};
film.ontimeupdate=tick;
film.onpause=()=>{$('play').textContent='Play';voice.pause();showControls()};
film.onended=()=>{if(repeat){seek(repeat.start);start()}};
film.onerror=()=>{$('alert').textContent='This browser cannot open the local video. Keep the MP4s beside Song Engine.html and open the page in a browser with H.264 support.'};
$('play').onclick=toggle;

$('minus').onclick=()=>go(position()-5);$('plus').onclick=()=>go(position()+5);
$('section').onchange=()=>go(song.scenes[$('section').selectedIndex].start,true);
$('loop').onclick=()=>{if(repeat)clearLoop();else loopRange(focusLine)};
$('speed').onclick=()=>{
  speed=speed===1 ? .75 : speed===.75 ? .5 : 1;
  $('speed').textContent=speed+'×';film.playbackRate=voice.playbackRate=speed;
};
$('solo').onclick=()=>setLayer(layer==='voice'?'mix':'voice');
$('backing').onclick=()=>setLayer(layer==='backing'?'mix':'backing');
$('mix').onclick=()=>setLayer('mix');
$('rehearsal').onclick=()=>setLayer(layer==='rehearsal'?'mix':'rehearsal');
voice.onerror=()=>{if(solo){setLayer('mix');$('alert').textContent='This layer is unavailable. Playing the stereo mix.'}};
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():room.requestFullscreen();
document.onfullscreenchange=()=>{$('full').textContent=document.fullscreenElement?'Exit':'Full screen';showControls()};
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||$('drawer').open||['SELECT','INPUT','TEXTAREA'].includes(e.target.tagName))return;
  const key=e.key.toLowerCase();
  if(key===' '&&['BUTTON','A'].includes(e.target.tagName))return;
  if(/^[1-9]$/.test(key)&&buttons[+key-1]){e.preventDefault();buttons[+key-1].click();return}
  const id=({' ':'play',l:'loop',v:'solo',f:'full',arrowleft:'minus',arrowright:'plus',b:'backing',r:'rehearsal',s:'showScore',t:'showLyrics',m:'showFilm'})[key];
  if(id){e.preventDefault();$(id).click()}
});
if(typeof ResizeObserver!=='undefined')new ResizeObserver(()=>{
  if(mode==='Lyrics'&&following&&lastRow)centerRow(lastRow);
  if(mode==='Score'){barIndex=-1;updateScore(position())}
}).observe(frame);
chooseSong(0);
