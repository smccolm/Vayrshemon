// Orthographic projection of Platinum.blend. Units are 0.1 mm. Each outline
// follows the same six normal arcs on the rolls and the sloping facet.
function platinumBridge(uid){
  const a=33*Math.PI/180;
  const shoulder=13.6*Math.sin(a), lip=10.3*(1-Math.sin(a));
  const width=shoulder+5.35+lip, radius=width+4.6;
  const u=70/Math.hypot(70,16), v=16/Math.hypot(70,16);
  const tip=318-radius/u, x=tip-(70-radius)*v/u;
  const n=t=>+t.toFixed(3);
  const outline=inset=>{
    const r=radius-inset, h=n(70-inset);
    const mx=n(tip+u*r), my=n(v*r), ex=n(x+u*r), ey=n(70-radius+v*r);
    const A='A'+n(r)+' '+n(r)+' 0 0 1 ';
    return 'M-'+n(x)+' -'+h+'H'+n(x)+A+ex+' -'+ey+'L'+mx+' -'+my+A+mx+' '+my+
      'L'+ex+' '+ey+A+n(x)+' '+h+'H-'+n(x)+A+'-'+ex+' '+ey+'L-'+mx+' '+my+
      A+'-'+mx+' -'+my+'L-'+ex+' -'+ey+A+'-'+n(x)+' -'+h+'Z';
  };
  let defs='',body='';
  const strip=(name,axis,stops,motion=0)=>{
    const [x1,y1,x2,y2]=axis;
    const light=motion?' data-reflection="'+motion+'"':'';
    defs+='<linearGradient id="'+uid(name)+'" gradientUnits="userSpaceOnUse" x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'"'+light+'>'+
        stops.map(([p,c,o=1])=>'<stop offset="'+p+'%" stop-color="#'+c+'" stop-opacity="'+o+'"/>').join('')+'</linearGradient>';
    return 'url(#'+uid(name)+')';
  };
  const layer=(d,fill,attrs='')=>'<path d="'+outline(d)+'" fill="'+fill+'" '+attrs+'/>';
  // Small cast shadow and a narrow dark seat under the lip.
  for(const [dy,op] of [[9,.08],[7,.12],[5,.21],[3,.34],[1,.54]]){
    body+=layer(-.6,'#010713','transform="translate('+n(dy*.24)+' '+dy+')" opacity="'+op+'"');
  }
  const across=[-318,0,318,0], down=[0,-70,0,70];
  const rim=strip('outerRoll',across,[[0,'293748'],[.6,'edf4ff'],[1.4,'667382'],[3.4,'152437'],
    [4.3,'e2eaf6'],[7,'ffffff'],[21,'c9d5e4'],[35,'fafbfe'],[51,'6a788b'],
    [72,'d2d9e3'],[88,'ffffff'],[94,'8895a9'],[96,'dfeaff'],[97,'273641'],[98.8,'dee4ed'],[100,'42556d']]);
  const sides=strip('sideWindows',down,[[0,'101c2c',0],[9,'20324a',0],[10,'182638',.3],[11,'293b55'],
    [16,'dce5f3'],[26,'ffffff'],[35,'eff1f2'],[46,'5c6a7c'],[49,'1f2c42'],[50,'faffff'],[51,'314155'],
    [56,'708199'],[65,'fcfcfd'],[77,'e1e8f1'],[86,'7e8997'],[89,'162535'],[91,'1a2c44',0],[100,'172638',0]]);
  const upper=strip('upperBank',across,[[0,'1b2634'],[3,'1a253a'],[5.8,'ffffff'],[28,'fcfcff'],
    [34,'d2dae4'],[39,'718095'],[53,'a2acb9'],[76,'e7e9ec'],[91,'ffffff'],[95,'ffffff'],[98,'364658'],[100,'182236']],.26);
  const lower=strip('lowerBank',across,[[0,'101a28'],[3,'314056'],[6,'ccd4df'],[12,'fafaf7'],
    [22,'adbac9'],[30,'394960'],[37,'192539'],[64,'132034'],[72,'303e51'],[85,'bcc5d0'],[93,'fffefa'],
    [96,'728095'],[100,'18263a']],.27);
  const roll=strip('rolledReturn',down,[[0,'061326'],[2,'192335',.78],[4,'4f6483',.44],[7,'ffffff',0],
    [7.8,'f9ffff',.56],[9,'ffffff',.70],[11,'c4d4e4',.18],[12,'081831',.32],
    [13.8,'1f2c3e',.84],[22,'a2b1c0',.32],[35,'f7feff',.3],[50,'192739',.66],[67,'8295ac',.2],
    [81,'ffffff',.45],[87,'111d36',.1],[88.4,'111e31',.59],[90,'1b2639',.28],[93,'30445d',.1],
    [96.5,'111726',.14],[97.8,'eaf2ff',.98],[99,'33405a'],[100,'111a2f']]);
  const edge=strip('turn',down,[[0,'ffffff'],[8,'ffffff'],[12,'fffffe'],[18,'b8c5d4'],
    [35,'6d829c'],[46,'344161'],[50,'ffffff'],[53,'495975'],[63,'7689a0'],[72,'ccd9e9'],[79,'a8b2c2'],
    [86,'8394a9'],[88,'d3dce5'],[91,'5b6274'],[100,'151b24']]);
  const sweep=strip('platinum',[-274,-128,274,128],[[0,'728196'],[6,'a0aebd'],[14,'dce2e9'],
    [22,'f8f8f9'],[28,'ffffff'],[30,'f9fafb'],[33,'c2cad4'],[37,'afb9c7'],[53,'8894a4'],
    [59,'778697'],[63,'8492a3'],[70,'b9c3cf'],[78,'f2f4f5'],[82,'fffefa'],[86,'f8f9fa'],
    [91,'c4ccd7'],[96,'8190a6'],[100,'6c7b8e']],1);
  // Light on the lower facet falls off towards the foot of the plate.
  defs+='<clipPath id="'+uid('lowerHalf')+'"><rect x="-325" y="0" width="650" height="74"/></clipPath>';
  const bottom='clip-path="url(#'+uid('lowerHalf')+')"';
  body+=layer(0,'#0b1526')+layer(.72,rim)+layer(1.85,'#283142')+
    layer(2.72,upper)+layer(2.72,lower,bottom)+layer(2.72,sides)+layer(2.72,roll);
  // As the chamfer turns, the narrow gaps between light banks fan out.
  const c=strip('corner',[-10,7,10,-7],[[0,'ffffff',0],[15,'ffffff',.79],[31,'61708a',.68],
    [42,'142139',.92],[56,'15243c',.97],[70,'798698',.94],[83,'f5f9ff',.76],[100,'ffffff',0]]);
  defs+='<clipPath id="'+uid('wrap')+'">'+layer(2.72,'black')+'</clipPath>';
  let corners='';
  for(const sx of [-1,1])for(const sy of [-1,1]){
    corners+='<path transform="translate('+n(sx*x)+' '+n(sy*(70-radius))+') scale('+sx+' '+sy+')" '+
      'd="M-22 -22H32V32H-22Z" fill="'+c+'"/>';
  }
  body+='<g clip-path="url(#'+uid('wrap')+')">'+corners+'</g>';
  body+=layer(width-shoulder*.54,rim,'opacity=".32"')+layer(width-1.6,edge)+layer(width,sweep);
  return {defs,body:'<g data-platinum="">'+body+'</g>'};
}

// The reflection responds only to a change of viewing position. Leave
// the outline, numeral positions and offline still at their native coordinates.
function bridgeLight(svg){
  const banks=[...svg.querySelectorAll('[data-reflection]')];
  const reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
  let target=0, pos=0, pending=0;
  function update(){
    pending=0;
    pos+=(target-pos)*.18;
    if(Math.abs(target-pos)<.1)pos=target;
    for(const bank of banks){
      if(pos)bank.setAttribute('gradientTransform','translate('+(pos*bank.dataset.reflection).toFixed(2)+' 0)');
      else bank.removeAttribute('gradientTransform');
    }
    if(pos!==target)pending=requestAnimationFrame(update);
  }
  function move(value){
    target=value;
    if(!pending)pending=requestAnimationFrame(update);
  }
  svg.addEventListener('pointermove',e=>{
    if(reduce.matches||e.pointerType==='touch')return;
    const b=svg.getBoundingClientRect();
    move(84*((e.clientX-b.left)/b.width-.5)+28*((e.clientY-b.top)/b.height-.5));
  });
  svg.addEventListener('pointerleave',()=>move(0));
}
