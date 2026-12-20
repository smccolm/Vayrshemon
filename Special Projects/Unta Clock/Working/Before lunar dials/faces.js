/* All drawing coordinates are in the dial plane. Every clock accepts the same
   integer, the number of local wall-clock seconds from midnight. */
function makeUntaClock(art, variant, tag) {
  const fix = v => +v.toFixed(4);
  const tau = Math.PI*2;
  const el = (name,attrs,body='') => '<'+name+' '+attrs+'>'+body+'</'+name+'>';
  const repeat = (size,fn) => Array.from({length:size},(_,i)=>fn(i)).join('');
  const shift = (x,y) => 'translate('+fix(x)+' '+fix(y)+')';
  const rot = a => 'rotate('+fix(a)+')';
  const group = (tf,body,more='') => el('g','transform="'+tf+'" '+more,body);
  const at = (x,y,body,more='') => group(shift(x,y),body,more);
  const turn = (a,body,more='') => group(rot(a),body,more);
  const uid = key => tag+'-'+key;
  const ref = key => 'url(#'+uid(key)+')';
  const r = (key,body) => '<g data-part="'+key+'">'+body+'</g>';
  const fade = (o,body) => el('g','opacity="'+o+'"',body);
  const draw = (fill,stroke,width) => 'fill="'+fill+'"'+(stroke?' stroke="'+stroke+'" stroke-width="'+width+'"':'');
  const path = (d,c='none',stroke,width=1,extra='') => '<path d="'+d+'" '+draw(c,stroke,width)+' '+extra+'/>';
  const disk = (x,y,rad,c='none',stroke,width=1) => '<circle cx="'+fix(x)+'" cy="'+fix(y)+'" r="'+fix(rad)+'" '+draw(c,stroke,width)+'/>';
  const ring = (rad,color,weight=1) => disk(0,0,rad,'none',color,weight);
  const box = (x,y,w,h,rad,c='none',stroke,width=1) => '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rad+'" '+draw(c,stroke,width)+'/>';
  const ray = (x,y,x2,y2,c,w=1) => path('M'+fix(x)+' '+fix(y)+'L'+fix(x2)+' '+fix(y2),'none',c,w);
  const mark = (a,r1,r2,color,w) => turn(a,ray(0,-r1,0,-r2,color,w));
  const xy = (a,dist) => [fix(Math.sin(a*tau/360)*dist),fix(-Math.cos(a*tau/360)*dist)];
  const rim = (a,rad,body) => at(...xy(a,rad),body);
  const arc = (a,b,radius) => 'M'+xy(a,radius).join(' ')+'A'+radius+' '+radius+' 0 '+(b-a>180?1:0)+' 1 '+xy(b,radius).join(' ');
  const sweep = (a,b,rad,c,w) => path(arc(a,b,rad),'none',c,w);
  const gradient = (id,colors,type='') => {
    const kind = type==='rad'?'radialGradient':'linearGradient';
    const settings = type==='rad'?'cx="42%" cy="32%" r="70%"':type==='y'?'x2="0" y2="1"':type==='x'?'x2="1" y2="0"':'x2="0.84" y2="1"';
    return el(kind,'id="'+uid(id)+'" '+settings,colors.split(' ').map((c,i,cs)=>'<stop offset="'+fix(i/(cs.length-1))+'" stop-color="'+c+'"/>').join(''));
  };
  const sun = (rad,c,count=12) => disk(0,0,rad*.53,c)+repeat(count,i=>mark(i*360/count,rad*.7,rad,c,rad*.107));
  // Draw the opaque lunar disk after all sky marks. Its lit limb and the
  // projected half-ellipse of the terminator share two antipodal tips.
  const moon = (size,lit,shadow,limb) => group('rotate(-35) scale('+size/60+')',
    disk(0,0,60,shadow,limb,1.3)+
    path('M0 -60A60 60 0 0 0 0 60A32 60 0 0 1 0 -60Z',lit),'data-lunar-disk=""');
  const star = (size,c) => group('scale('+fix(size/10)+')',path('M0 -11Q1 -1 9 0Q1 1 0 11Q-1 1 -9 0Q-1 -1 0 -11Z',c));
  const ct = (key,content) => el('g','id="'+uid(key)+'"',content);
  // Use the exact outside paths as the silhouette. The original hollow glyph
  // supplies the edge, with a separate tint confined to the interior.
  const glyphDefs = art.numerals.map((d,i) => ct('d'+i,
      path(d.slice(0,d.indexOf('M',1)),'var(--core)')+path(d,'var(--edge)'))).join('')+
      ct('sep',path(art.group,'var(--edge)'))+
      ct('word',art.signature.map((d,i)=>at(art.origins[i],0,path(d,'currentColor'))).join(''));
  const use = (id,x=0) => '<use href="#'+uid(id)+'" x="'+x+'"/>';
  const signature = (x,y,w,color) => group(shift(x,y)+' scale('+w/1140+' '+(-w/1140)+') translate(-590 -73)',use('word'),'color="'+color+'"');
  const digits = (n,length=1) => Math.floor(n).toString(12).toUpperCase().padStart(length,'0');
  const count = n => {const d=digits(n,5);return d[0]+','+d.slice(1);};
  function num(s,x,y,height,edge,core='none',spacing=18,key='') {
    let off = 0;
    const shapes = [...s].map(ch=>{
      const sep = ch===',';
      const u = use(sep?'sep':'d'+parseInt(ch,12),sep?off-9:off-20);
      off+=(sep?108:229)+spacing;
      return u;
    }).join('');
    const tf=shift(x,y)+' scale('+(height/258)+' '+(-height/258)+') translate('+(-(off-spacing)/2)+' -159)';
    return group(tf,shapes,'style="--edge:'+edge+';--core:'+core+'"'+(key?' data-counter="'+key+'"':''));
  }
  const medallion = (radius,light,dark) => disk(0,0,radius,dark)+disk(0,0,radius*.86,light)+disk(0,0,radius*.55,dark)+disk(0,0,radius*.22,light);
  const gold = ref('gold'), rimGold=ref('rimGold');
  let defs = glyphDefs+gradient('gold','#a8752f #fbe6a7 #cd9549 #885728 #e4b970 #fff0b8 #b58146')+
    gradient('rimGold','#8f622c #edc27b #fff1ba #be864a #efd495 #a16930 #f3ca86 #ffedb5 #a77539','x');
  function porcelain() {
    const ink='#152f48',edge='#0a233e',line='#ae8347',cream='#fbf5e5',red='var(--unta-accent,#ba3426)';
    defs+=gradient('paper','#fffef6 #fcf7ea #f9f3e6 #f4e9d5 #e5d3b4','rad')+
      gradient('blued','#112641 #285272 #254567 #101c34','x')+
      gradient('lip','#091a2e #31607d #0b2037 #142d40 #405e71 #102436');
    let s=disk(0,0,486,ref('lip'),edge,2)+ring(481,gold,4)+ring(473,ink,5)+
      ring(466,rimGold,9)+disk(0,0,461,ref('paper'),edge,2)+ring(451,line,1.5)+ring(443,ink,2)+ring(412,ink,2.1);
    s+=repeat(60,i=>turn(6*i,i%5===0?
      path('M-6 -443H6L4 -412H-4Z',ink)+disk(0,-427.5,3.7,cream):
      ray(0,-443,0,-412,ink,2.6)));
    s+=repeat(12,i=>rim(i*30,398,disk(0,0,5.7,line)+disk(-1,-1,2.7,'#e8bf6c'))+
      rim(i*30,344,num(digits(i||12),0,0,i?71:66,edge,'#50708a',17)));
    s+=ring(281,line,1)+ring(277,line,.95)+repeat(12,i=>rim(15+i*30,279,disk(0,0,4,cream,line,1.4)));
    // Rose-engine ellipses on the inner ground. Keep the signature field clear.
    s+=fade(.23,repeat(72,i=>turn(5*i,path('M0 -272C39 -262 58 -235 0 -197C-58 -235 -39 -262 0 -272Z','none',line,1.15))));
    s+=ring(191,line,.95)+signature(0,-139,135,ink);
    s+=at(0,135,ray(-106,0,-50,0,line,1.6)+ray(50,0,106,0,line,1.6)+disk(-46,0,2.6,line)+disk(46,0,2.6,line)+
       ring(37,ink,1.3)+ring(33,line,1)+el('g','data-day="sun"',sun(24,line))+el('g','data-day="moon" style="display:none"',moon(23,ink,'#e4d9c1',line)));
    function hand(len,wide,hole) {
      const v=len-(wide?54:65);
      const d='M0 '+(-len)+'L'+(wide?9:6)+' '+(-v-hole+2)+'A'+(hole+8)+' '+(hole+8)+' 0 0 1 '+(wide?10:7)+' '+(-v+hole)+
        'L'+(wide?16:10)+' -44Q'+(wide?17:10)+' -27 9 -15L9 3L0 15L-9 3L-9 -15Q'+(wide?-17:-10)+' -27 '+(wide?-16:-10)+' -44L'+(wide?-10:-7)+' '+(-v+hole)+
        'A'+(hole+8)+' '+(hole+8)+' 0 0 1 '+(wide?-9:-6)+' '+(-v-hole+2)+'Z M0 '+(-v-hole)+'a'+hole+' '+hole+' 0 1 0 0 '+(2*hole)+'a'+hole+' '+hole+' 0 1 0 0 '+(-2*hole)+'Z';
      return path(d,ref('blued'),edge,2,'fill-rule="evenodd"')+
        ray(-3,-44,-3,-v+hole+9,'#8cabc0',1.9)+disk(0,-v,hole+2,'none','#b58849',2.3);
    }
    s+=r('hour',hand(265,true,18))+r('minute',hand(411,false,13));
    s+=r('second',path('M0 -437L2.6 -385L2.6 86H-2.6L-2.6 -385Z',red)+disk(0,77,12,red)+disk(0,77,6.8,cream));
    return s+medallion(23,gold,ink)+disk(0,0,6,red);
  }
  function meridian() {
    const deep='#08172e',blue='#102947',sand='#f6d598',ivory='#ffefc9',goldInk='#cfa867';
    const accent='var(--unta-accent,#ffb957)';
    defs+=gradient('sky','#1a4263 #102d51 #0a1d39 #07152c','rad')+
      gradient('edge','#030b19 #1a3857 #061426 #0a1a30 #26435e #061225')+
      gradient('sunlight','#fff7cb #f4c66e #ed9b41','y')+gradient('dusk','#285071 #19395c #141c39 #0d1430','y')+
      gradient('earthshine','#284363 #162c4a #0a1931','x')+gradient('moonlight','#fff1bd #f8d897 #e5b76a','x');
    let s=disk(0,0,486,ref('edge'),'#030d20',2.4)+ring(480,gold,4)+ring(470,gold,1.75)+
      disk(0,0,465,deep,goldInk,2)+ring(455,goldInk,1.2)+ring(432,goldInk,1.2);
    s+=repeat(144,i=>mark(2.5*i,455,i%6?i%3?444:437:432,i%6?goldInk:ivory,i%6?i%3?1.7:2.7:4.3));
    s+=repeat(24,h=>{
      const a=180+h*15;
      return rim(a,392,num(digits(h),0,0,h%6?35:37,ivory,h%6?'#edc98f':'#fff2cd',22))+
        turn(a+7.5,path('M0 -398L3.5 -392L0 -386L-3.5 -392Z',goldInk));
    });
    s+=ring(351,goldInk,1.65)+disk(0,0,347,ref('sky'),goldInk,1.4);
    s+=sweep(-90,90,337,'#bd9557',7)+sweep(90,270,337,'#6289a9',7)+ring(327,goldInk,1.3);
    s+=repeat(24,i=>mark(15*i,332,342,deep,2.3));
    // Upper vault and lower celestial hemisphere meet at the seconds cartouche.
    s+=disk(0,0,311,ref('dusk'),goldInk,1.2)+ring(305,goldInk,.9);
    s+=fade(.65,repeat(61,i=>{
      const a=i*3-90;
      const x=Math.sin(a*tau/360),y=-Math.cos(a*tau/360);
      const outer=71*y+Math.sqrt(300**2-71**2*x*x);
      const p=i%6===0?114:i%2===0?119:135;
      return at(0,-71,mark(a,p,outer-(i%2?8:1),sand,i%6===0?2.2:1));
    }));
    s+=at(0,-71,sweep(-90,90,105,goldInk,1.5)+sweep(-90,90,100,goldInk,1.2)+
       repeat(25,i=>turn(i*7.5-90,path(i%2?'M-4 -49L0 -77L4 -49Z':'M-5 -47L0 -96L5 -47Z',sand)))+
       path('M-43 0A43 43 0 0 1 43 0Z',ref('sunlight')));
    s+=fade(.52,repeat(5,i=>sweep(105,255,139+i*38,'#7896b2',1)));
    let seed=4724;const plotted=[];
    const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
    for(let i=0;i<230;i++){
      const x=random()*578-289,y=random()*210+82;
      if(x*x+y*y<294*294 && Math.hypot(x,y-183)>73 && Math.hypot(x-30,y-140)>39) {
        const size=random()*1.65+.55, hue=random()>.32?'#93aec5':ivory; if(plotted.some(([a,b])=>Math.hypot(x-a,y-b)<6)||[[167,132],[120,207],[237,105]].some(([a,b])=>Math.hypot(Math.abs(x)-a,y-b)<16))continue; plotted.push([x,y]);s+=disk(x,y,size,hue);
      }
    }
    s+=at(62,106,star(12,ivory));
    for(const sign of [-1,1]) {
      s+=at(167*sign,132,star(12,ivory))+at(120*sign,207,star(9,sand))+at(237*sign,105,star(7,sand));
    }
    s+=at(0,183,moon(60,ref('moonlight'),ref('earthshine'),'#738ba4'));
    s+=path('M-302 -70H302L318 0L302 70H-302L-318 0Z',deep,goldInk,2);
    s+=ray(-295,-61,295,-61,sand,.95)+ray(-295,61,295,61,sand,.95);
    s+=num('0,0000',0,0,79,ivory,'#d6ac67',25,'day');
    s+=at(-260,0,star(13,sand))+at(260,0,star(13,sand));
    s+=r('day',path('M0 -352L18 -331L0 -311L-18 -331Z',accent,'#3e2614',2.5)+disk(0,-334,7.7,deep)+disk(0,-334,3,ivory)+
      path('M0 -431L-8 -445H8Z',accent));
    return s;
  }
  function regulator() {
    const base='#082f2e',mid='#124e48',dark='#032721',brass='#c69658',bright='#ffe7b3',cream='#fff2d5';
    const accent='var(--unta-accent,#ff7252)';
    defs+=gradient('case','#051c19 #245249 #092924 #3a6957 #09241f')+
      gradient('verdigris','#186055 #114d47 #0d403c #0a302e','rad')+
      gradient('lace','#f1e2be #fff3d4 #f9eac3 #e4cfa6','rad');
    const bevel=(w,h,z,c,st,sw)=>{
      const x=w/2,y=h/2;
      return path('M'+(z-x)+' '+(-y)+'H'+(x-z)+'L'+x+' '+(z-y)+'V'+(y-z)+'L'+(x-z)+' '+y+'H'+(z-x)+'L'+(-x)+' '+(y-z)+'V'+(z-y)+'Z',c,st,sw);
    };
    let s=bevel(936,902,100,ref('case'),dark,3)+bevel(922,888,96,'none',gold,5)+
      bevel(900,866,91,ref('verdigris'),gold,3)+bevel(888,854,88,'none',brass,1.35);
    const fan=path(arc(-82,82,365)+'L0 0Z',dark,brass,3)+sweep(-82,82,357,brass,1.4)+repeat(2,i=>rim(i?78.5:-78.5,330,star(9,brass)))+
      sweep(-82,82,308,brass,1.25)+sweep(-82,82,226,brass,1.25);
    let scale=fan;
    for(let k=0;k<5;k++){
      scale+=sweep(-75+k*36+.24,Math.min(75,-75+(k+1)*36)-.24,350,k%2?brass:bright,7);
    }
    scale+=repeat(50,i=>{
      const a=i*3-73.5;
      return mark(a,339,i%6?i%3?321:313:308,i%6?bright:cream,i%6?2.5:5.5)+
       (i%6===0?rim(a,267,num(digits(i,2),0,0,29,cream,bright,25)):'');
    });
    scale+=repeat(2,k=>sweep(-82,82,125+7*k,brass,1.15));
    scale+=fade(.65,repeat(50,i=>mark(-73.5+i*3,134,i%6===0?220:160,brass,1.25)));
    scale+=r('blocks',path('M0 -346L8 -309L-8 -309Z M0 -224L6 -44L13 -18L0 0L-13 -18L-6 -44Z',accent,dark,1.4)+ray(0,-174,0,-66,bright,1.8));
    scale+=medallion(24,gold,dark);
    s+=at(0,-37,scale);
    for (let i of [-1,1]){
      s+=group('scale('+i+' 1)',repeat(3,j=>ray(146+32*j,-28-13*j,411,-28-13*j,brass,j===0?3:1.4))+
        path('M204 45H381L397 61L381 77H204L188 61Z','none',brass,1.5)+ray(205,61,379,61,brass,1.2)+
        path('M374 61L362 55V67Z',brass));
    }
    s+=box(-166,11,332,100,12,base,brass,2.6)+box(-160,17,320,88,7,dark,brass,1)+num('0,0000',0,61,53,cream,'#cbac76',25,'day');
    s+=repeat(3,i=>{
      
      const x=281*(i-1);
      let sub=disk(0,0,135,dark,brass,2)+disk(0,0,130,ref('lace'),gold,5)+ring(119,dark,1.5);
      sub+=repeat(12,j=>mark(30*j,119,108,mid,j%3===0?5:3)+rim(j*30,89,num(digits(j),0,0,27,dark,'#275b4b')));
      sub+=ring(64,brass,1.4)+ring(59,brass,.85);
      sub+=r('low'+i,path('M0 -65L8 -24L6 27H-6L-8 -24Z',i===2?'#b33523':mid,dark,1.6)+path('M0 -55L0 -9H-5Z',i===2?accent:'#41897a'));
      sub+=medallion(12,gold,dark);
      return at(x,270,sub);
    });
    s+=repeat(2,i=>at(i?140.5:-140.5,270,path('M0 -68L9 -50L0 -32L-9 -50ZM0 68L9 50L0 32L-9 50Z',brass)));
    return s;
  }
  function signal() {
    const night='#202327',white='#fff9e8',orange='var(--unta-accent,#ee512e)';
    const palettes=[[night,white,'#545656',orange],[white,night,'#dad7c9',orange],[orange,night,'#be4229',white]];
    const bounds=box(-452,-453,904,906,85,night);
    defs+=el('clipPath','id="'+uid('window')+'"',bounds);
    let rows='';
    for(let j=0;j<3;j++){
      const [bg,ink,muted,hot]=palettes[j];
      const ticks=j===0?24:60, major=j===0?2:5;
      let dial=disk(0,0,124,bg,ink,2.8);
      dial+=repeat(ticks,i=>mark(i*360/ticks,116,i%major===0?94:104,ink,i%major===0?6:3.2));
      dial+=r('pulse'+j,path('M0 -94L10 -70H-10Z',hot)+ray(0,-77,0,0,ink,9)+disk(0,-77,6,hot));
      dial+=disk(0,0,14,ink)+disk(0,0,6,hot);
      const row=box(-453,-151.1,906,302.2,0,bg)+at(257,0,dial)+
        num('00',-125,0,201,ink,['#c4c6ba','#53575a','#453031'][j],49,'time'+j)+
        repeat(j+1,i=>box(-395,-(j*29+19)/2+29*i,31,19,2,hot));
      rows+=at(0,-302+302*j,row);
    }
    return el('g','clip-path="'+ref('window')+'"',rows);
  }
  const designs=[porcelain,meridian,regulator,signal];
  const names=['Porcelain','Meridian','Regulator','Signal'];
  const face=designs[variant]();
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" role="img" aria-label="'+names[variant]+'"><title>'+names[variant]+'</title><defs>'+defs+'</defs>'+at(500,500,face)+'</svg>';
  function mount(host) {
    host.innerHTML=svg;
    const root=host.firstElementChild;
    const fixed = {};
    for(const p of root.querySelectorAll('[data-part]')) fixed[p.dataset.part]=p;
    const counters = [...root.querySelectorAll('[data-counter]')].map(g=>[g.dataset.counter,[...g.querySelectorAll('use')]]);
    const daytime = root.querySelector('[data-day="sun"]'), night = root.querySelector('[data-day="moon"]');
    function rotate(part,deg){fixed[part].setAttribute('transform',rot(deg));}
    function update(seconds){
      const t=Math.max(0,Math.min(Math.floor(seconds),86399)), hh=Math.floor(t/3600),mm=Math.floor(t/60)%60,ss=t%60;
      const values={day:count(t),time0:digits(hh,2),time1:digits(mm,2),time2:digits(ss,2)};
      for(const [key,nodes] of counters) {
        [...values[key]].forEach((ch,i)=>{
          const url='#'+uid(ch===','?'sep':'d'+parseInt(ch,12));
          if(nodes[i].getAttribute('href')!==url) nodes[i].setAttribute('href',url);
        });
      }
      if(variant===0){
        rotate('hour',t%43200/120);
        rotate('minute',t%3600/10);
        rotate('second',ss*6);
        const day=hh>=6 && hh<18;
        daytime.style.display=day?'':'none';
        night.style.display=day?'none':'';
      } else if(variant===1) {
        rotate('day',t/240-180);
      } else if(variant===2) {
        rotate('blocks',Math.floor(t/1728)*3-73.5);
        for(let j=0;j<3;j++)rotate('low'+j,(Math.floor(t/12**(2-j))%12)*30);
      } else {
        rotate('pulse0',t/240);
        rotate('pulse1',t%3600/10);
        rotate('pulse2',ss*6);
      }
      root.setAttribute('aria-label',names[variant]+' at '+[hh,mm,ss].map(k=>String(k).padStart(2,'0')).join(':')+' local time, '+values.day+' seconds since midnight in base twelve');
    }
    return update;
  }
  return mount;
}
