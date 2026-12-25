/* Offline tests for the interactive controls with a deterministic audio/video clock. */
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('Song Engine.html','utf8');
class Mock{
 constructor(id){Object.assign(this,{id,style:{setProperty(k,v){this[k]=v}},children:[],value:'',open:false,currentTime:0,paused:true,readyState:4,playbackRate:1,selectedIndex:0,classList:{keys:new Set(),remove(k){this.keys.delete(k)},add(k){this.keys.add(k)},toggle(k,on){if(on)this.add(k);else this.remove(k)}}})}
 setAttribute(k,v){this[k]=v}
 click(shiftKey=false){this.onclick({shiftKey})}
 append(...items){this.children.push(...items)}
 removeAttribute(k){delete this[k]}
 showModal(){this.open=true}
 close(){this.open=false}
 replaceChildren(...children){this.children=children}
 load(){assert.ok(fs.existsSync(this.src));this.currentTime=0;this.onloadedmetadata?.()}
 play(){this.paused=false;this.onplay?.();this.onplaying?.();return Promise.resolve()}
 pause(){this.paused=true;this.onpause?.()}
 getBoundingClientRect(){return {width:1280,height:720,left:52,top:36}}
}
const dom=new Map(Array.from(html.matchAll(/ id="(\w+)"/g),m=>[m[1],new Mock(m[1])]));
const doc={createElement:name=>new Mock(name),getElementById:id=>dom.get(id),addEventListener(){}};
const c=vm.createContext({document:doc,Option:class{constructor(name,value){this.name=name;this.value=value}},clearTimeout(){},setTimeout(){},requestAnimationFrame(){},cancelAnimationFrame(){},console,fs,assert});
for(const [,file] of html.matchAll(/<script src="([^"]+)"/g))vm.runInContext(fs.readFileSync(file,'utf8'),c,{filename:file});
vm.runInContext("("+function tests(){
 for(const i of [0,1]){
   switchTake(i);assert.equal(which,i);assert.equal(song,takes[i]);
   assert.equal(song.movie,film.src);
   for(const a of ['movie','sheet','subs'])assert.ok(fs.existsSync($(a).href));
   assert.equal($('section').children.length,song.scenes.length);
   let boxes=0;
   for(const id of ['score','vocals','xml','midi','expression','movie','sheet','subs'])assert.ok(fs.existsSync($(id).href),$(id).href);
   assert.equal(song.scenes[0].page,-1);assert.equal(song.scenes.at(-1).page,-2);
   assert.ok(song.scenes.slice(1,-1).every(sc=>sc.page>=0));
   for(const sc of song.scenes.slice(1,-1)){
      for(const [idx,k] of song.pages[sc.page].rows.entries()){
        const row=song.rows[k],early=row.a-.2;
        for(const [l,u,r,b] of row.words[0].boxes){
           assert.equal(locate((l+r)/2,(u+b)/2,early)?.row,row,'next line ready at '+early);
        }
      }
   }
   for(let sc of song.scenes){
     $('section').selectedIndex=song.scenes.indexOf(sc);$('section').onchange();
     assert.equal(film.currentTime,sc.start);assert.equal(film.paused,false);
     if(sc.page<0)continue;
     for(const k of song.pages[sc.page].rows)for(const w of song.rows[k].words){
       for(const [l,u,r,b] of w.boxes){
         const p=locate((l+r)/2,(u+b)/2,(w.a+w.b)/2);
         assert.equal(p.row,song.rows[k]);assert.ok(p.word===w||p.word.cols.some((c,n)=>w.cols[n]===c));
         boxes++;
       }
     }
   }
   for(const y of [78,225,226,385,386,413,439,443]){
      for(const fraction of [0,.25,.5,.75,1]){
         const aim=locate(48+1824*fraction,y,103);
         assert.equal(aim.seek,song.length*fraction);
      }
   }
   assert.equal(locate(960,444,103),null);
   const row=song.rows.find(r=>r.key==='18'),w=row.words[1];go(w.a);
   const [l,u,r,b]=w.boxes[3];
   const e={clientX:52+(l+r)/3,clientY:36+(u+b)/3,shiftKey:true};
   frame.onpointermove(e);frame.onclick(e);assert.equal(focusLine,row);assert.equal(film.currentTime,repeat.start);
   film.currentTime=repeat.end;tick();assert.equal(film.currentTime,repeat.start);
   $('loop').click();assert.equal(repeat,null);$('solo').click();assert.equal(film.muted,true);
   assert.equal(voice.paused,false);assert.equal(voice.currentTime,film.currentTime);
   $('speed').click();assert.equal(film.playbackRate,.75);assert.equal(voice.playbackRate,.75);
   $('speed').click();assert.equal(film.playbackRate,.5);$('speed').click();assert.equal(film.playbackRate,1);
   $('solo').click();assert.equal(film.muted,false);assert.equal(voice.paused,true);
   $('play').click();assert.equal(film.paused,true);
   $('plus').click();const t=position();$('minus').click();assert.equal(position(),t-5);
   const n=sceneAt(song,position());$('loop').click();assert.equal(repeat.start,song.scenes[n].start);
   frame.onclick({clientX:692,clientY:198});assert.equal(repeat,null);assert.equal(film.currentTime,song.length/2);
   $('rehearsal').click();assert.equal(voice.src,song.files.rehearsal);assert.equal(film.muted,true);
   $('backing').click();assert.equal(voice.src,song.backing);assert.equal(film.muted,true);
   $('files').click();assert.ok($('drawer').open);assert.ok(fs.existsSync($('coverImage').src));$('closeDrawer').click();
   $('study').click();$('hooks').children[0].click();assert.equal(position(),song.measurements.hookAnchors[0]);
   $('variations').children[0].click();assert.equal(mode,'Lyrics');assert.equal($('drawer').open,false);
   $('query').value='FAWE';$('query').oninput();assert.ok(lines.some(x=>!x.hidden)&&lines.some(x=>x.hidden));
   $('follow').click();assert.ok(following&&lines.every(x=>!x.hidden));
   for(const r of song.rows)for(const x of r.words){
     go((x.a+x.b)/2);assert.ok(activeWords.includes(x));assert.equal(wordButtons.get(x).length,4);
     assert.ok(wordButtons.get(x).every(b=>b.classList.keys.has('live')));
   }
   $('showScore').click();
   for(let n=0;n<song.score.counts.length;n++){
     jumpBar(n);assert.equal(barIndex,n);assert.ok(fs.existsSync($('notes').src));
     const j=n-system.first;assert.ok($('barTargets').children[j]);
     $('barTargets').children[j].click(true);
     assert.equal(repeat.start,song.score.bars[n]);assert.equal(repeat.end,song.score.bars[n+1]);
     film.currentTime=repeat.end;tick();assert.equal(position(),repeat.start);
     $('loopBar').click();assert.equal(repeat,null);
   }
   go(song.screenEnd-.1);assert.ok(voice.paused);assert.ok($('measure').hidden);
   $('mix').click();$('showFilm').click();
   go(row.a);switchTake(1-i);assert.equal(song.rows.find(r=>r.a===position())?.key,row.key);assert.equal(song.scenes[sceneAt(song,position())].name,'Give her a sister');
   $('study').click();$('pairs').children[4].click();
   assert.equal(which,0);assert.equal(layer,'backing');assert.equal(position(),album.pairs[4].ranges[0][0]);
   film.currentTime=comparison.end;tick();assert.equal(which,1);assert.equal(position(),album.pairs[4].ranges[1][0]);
   film.currentTime=comparison.end;tick();assert.equal(comparison,null);assert.ok(film.paused);$('mix').click();
   console.log('Take',i+1,'passed',boxes,'word targets, sections, seeking, loop, layers, playback speed and cross-take position.');
 }
 assert.equal(collection.length,12);
 let targets=0;
 $('showScore').click();$('solo').click();
 for(let j=1;j<collection.length;j++){
   $('songChoice').selectedIndex=j;$('songChoice').onchange();
   assert.equal(which,0);assert.equal(song,collection[j].takes[0]);
   assert.equal(position(),0);assert.equal(layer,'mix');assert.equal(mode==='Score',false);
   assert.ok($('solo').hidden&&$('takeButtons').hidden&&$('showScore').hidden);
   assert.ok($('pairsPanel').hidden&&$('ideasPanel').hidden&&$('lessonsPanel').hidden);
   assert.equal($('submitted').textContent,activeAlbum.source);
   assert.equal($('styleText').textContent,activeAlbum.style);
   for(const id of ['movie','sheet','card','record'])assert.ok(fs.existsSync($(id).href),$(id).href);
   $('showLyrics').click();
   const first=song.rows[0],word=first.words[0];
   $('query').value=word.cols[1];$('query').oninput();
   assert.ok(!lines[0].hidden);
   $('follow').click();
   seek((word.a+word.b)/2);assert.ok(activeWords.includes(word));
   for(const row of song.rows)for(const w of row.words)for(const [l,u,r,b] of w.boxes){
     const hit=locate((l+r)/2,(u+b)/2,(w.a+w.b)/2);
     assert.equal(hit?.row,row,song.title+' at '+w.a);
     targets++;
   }
   loopRange(first);assert.ok(repeat);$('showFilm').click();
 }
 chooseSong(0);
 assert.equal(song,takes[0]);assert.equal(repeat,null);
 assert.ok(!$('showScore').hidden&&!$('takeButtons').hidden&&!$('solo').hidden);
 assert.equal(targets,5100);
 console.log('Eleven additional films passed',targets,'word targets, search, song changes and layer resets.');
}.toString()+")()",c);
