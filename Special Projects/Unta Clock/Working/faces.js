/* All drawing coordinates are in the dial plane. Every clock accepts the same
   integer, the number of local wall-clock seconds from midnight. */
function makeLunarClock(art, variant, tag) {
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
  const moon = size => group('scale('+size/60+')',
    disk(0,0,60,ref('earthshine'),'#7185a1',1.6)+
    path('M0 -60A60 60 0 0 1 0 60Z',ref('moonlight'),null,0,'data-lit=""'),'data-lunar-disk=""');
  const star = (size,c) => group('scale('+fix(size/10)+')',path('M0 -11Q1 -1 9 0Q1 1 0 11Q-1 1 -9 0Q-1 -1 0 -11Z',c));
  const glyphDefs=cutGold(DieSet,art,variant===0,uid);
  const use = (id,x=0) => '<use href="#'+uid(id)+'" x="'+x+'"/>';
  const digits = (n,length=1) => Math.floor(n).toString(12).toUpperCase().padStart(length,'0');
  const count = n => {const d=digits(n,5);return d[0]+','+d.slice(1);};
  const numeralId=(ch,key)=>ch===','?'sep':(key==='day'?'b':'d')+parseInt(ch,12);
  function num(s,x,y,height,spacing=18,key='') {
    let off = 0;
    const shapes = [...s].map(ch=>{
      const sep = ch===',';
      const u = use(numeralId(ch,key),sep?off-9:off-20);
      off+=(sep?108:229)+spacing;
      return u;
    }).join('');
    const tf=shift(x,y)+' scale('+(height/258)+' '+(-height/258)+') translate('+(-(off-spacing)/2)+' -159)';
    return group(tf,shapes,key?'data-counter="'+key+'"':'');
  }
  const medallion = (radius,light,dark) => disk(0,0,radius,dark)+disk(0,0,radius*.86,light)+disk(0,0,radius*.55,dark)+disk(0,0,radius*.22,light);
  const gold = ref('gold'), rimGold=ref('rimGold');
  let defs = glyphDefs+gradient('gold','#a8752f #fbe6a7 #cd9549 #885728 #e4b970 #fff0b8 #b58146')+
    gradient('rimGold','#8f622c #edc27b #fff1ba #be864a #efd495 #a16930 #f3ca86 #ffedb5 #a77539','x');
  defs+=gradient('earthshine','#273f60 #152b4a #09172e','rad')+
    gradient('moonlight','#fff5c8 #f8d38b #dca75e','rad');
  function porcelain() {
    const ink='#152f48',edge='#0a233e',line='#ae8347',cream='#fbf5e5',red='var(--dial-accent,#ba3426)';
    defs+=gradient('paper','#fffef6 #fcf7ea #f9f3e6 #f4e9d5 #e5d3b4','rad')+
      gradient('blued','#112641 #285272 #254567 #101c34','x')+
      gradient('lip','#091a2e #31607d #0b2037 #142d40 #405e71 #102436');
    let s=disk(0,0,486,ref('lip'),edge,2)+ring(481,gold,4)+ring(473,ink,5)+
      ring(466,rimGold,9)+disk(0,0,461,ref('paper'),edge,2)+ring(451,line,1.5)+ring(443,ink,2)+ring(412,ink,2.1);
    s+=repeat(60,i=>turn(6*i,i%5===0?
      path('M-6 -443H6L4 -412H-4Z',ink)+disk(0,-427.5,3.7,cream):
      ray(0,-443,0,-412,ink,2.6)));
    s+=repeat(12,i=>rim(i*30,398,disk(0,0,5.7,line)+disk(-1,-1,2.7,'#e8bf6c'))+
      rim(i*30,344,num(digits(i||12),0,0,i?71:66,21)));
    s+=ring(281,line,1)+ring(277,line,.95)+repeat(12,i=>rim(15+i*30,279,disk(0,0,4,cream,line,1.4)));
    // Rose-engine ellipses encircle the unlettered center.
    s+=fade(.23,repeat(72,i=>turn(5*i,path('M0 -272C39 -262 58 -235 0 -197C-58 -235 -39 -262 0 -272Z','none',line,1.15))));
    s+=ring(191,line,.95);
    s+=at(0,121,ray(-117,0,-72,0,line,1.6)+ray(72,0,117,0,line,1.6)+disk(-68,0,2.6,line)+disk(68,0,2.6,line)+
       disk(0,0,57,ink)+ring(54,gold,3.4)+ring(48,'#947343',1.2)+moon(43));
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
    const accent='var(--dial-accent,#ffb957)';
    defs+=gradient('sky','#1a4263 #102d51 #0a1d39 #07152c','rad')+
      gradient('edge','#030b19 #1a3857 #061426 #0a1a30 #26435e #061225')+
      gradient('sunlight','#fff7cb #f4c66e #ed9b41','y')+gradient('dusk','#285071 #19395c #141c39 #0d1430','y');
    let s=disk(0,0,486,ref('edge'),'#030d20',2.4)+ring(480,gold,4)+ring(470,gold,1.75)+
      disk(0,0,465,deep,goldInk,2)+ring(455,goldInk,1.2)+ring(432,goldInk,1.2);
    s+=repeat(144,i=>mark(2.5*i,455,i%6?i%3?444:437:432,i%6?goldInk:ivory,i%6?i%3?1.7:2.7:4.3));
    s+=repeat(24,h=>{
      const a=180+h*15;
      return rim(a,392,num(digits(h),0,0,h%6?35:37,23))+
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
    s+=at(0,183,moon(60));
    const bridge=platinumBridge(uid);
    defs+=bridge.defs;
    s+=bridge.body;
    s+=num('0,0000',0,0,79,28,'day');
    const finial=star(14,deep)+star(11,gold);
    s+=at(-260,0,finial)+at(260,0,finial);
    s+=r('day',path('M0 -352L18 -331L0 -311L-18 -331Z',accent,'#3e2614',2.5)+disk(0,-334,7.7,deep)+disk(0,-334,3,ivory)+
      path('M0 -431L-8 -445H8Z',accent));
    return s;
  }
  const designs=[porcelain,meridian];
  const names=['Porcelain','Meridian'];
  const face=designs[variant]();
  const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" role="img" aria-label="'+names[variant]+'"><title>'+names[variant]+'</title><defs>'+defs+'</defs>'+at(500,500,face)+'</svg>';
  function mount(host) {
    host.innerHTML=svg;
    const root=host.firstElementChild;
    if(variant===1)bridgeLight(root);
    const fixed = {};
    for(const p of root.querySelectorAll('[data-part]')) fixed[p.dataset.part]=p;
    const counters = [...root.querySelectorAll('[data-counter]')].map(g=>[g.dataset.counter,[...g.querySelectorAll('use')]]);
    const lit=root.querySelector('[data-lit]');
    let lastMoon=null;
    function rotate(part,deg){fixed[part].setAttribute('transform',rot(deg));}
    function update(seconds,reading){
      if(!reading&&!lastMoon)reading=lunarReading(new Date());
      if(reading&&reading.utc!==lastMoon?.utc){
        lit.setAttribute('d',reading.lit);
        lit.setAttribute('transform',rot(reading.tilt));
        root.setAttribute('data-lunar-utc',reading.utc);
        root.setAttribute('data-illumination',reading.k.toFixed(8));
        lastMoon=reading;
      }
      const t=Math.max(0,Math.min(Math.floor(seconds),86399)), hh=Math.floor(t/3600),mm=Math.floor(t/60)%60,ss=t%60;
      const values={day:count(t)};
      for(const [key,nodes] of counters) {
        [...values[key]].forEach((ch,i)=>{
          const url='#'+uid(numeralId(ch,key));
          if(nodes[i].getAttribute('href')!==url) nodes[i].setAttribute('href',url);
        });
      }
      if(variant===0){
        rotate('hour',t%43200/120);
        rotate('minute',t%3600/10);
        rotate('second',ss*6);
      } else {
        rotate('day',t/240-180);
      }
      root.setAttribute('aria-label',names[variant]+' at '+[hh,mm,ss].map(k=>String(k).padStart(2,'0')).join(':')+' local time, '+values.day+' seconds since midnight in base twelve, '+lastMoon.label);
    }
    return update;
  }
  return mount;
}
