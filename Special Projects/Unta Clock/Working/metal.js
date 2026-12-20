// Parallel projection of the same closed relief that cast.py passes to Blender.
// Keep the native face and join only the two original contours with gold facets.
function cutGold(mesh,art,porcelain,uid){
  const url=k=>'url(#'+uid(k)+')';
  const ref=(id,body)=>'<g id="'+uid(id)+'">'+body+'</g>';
  const line=(id,p,colors)=>{
    const [x,y,u,v]=p, c=colors.split(' ');
    return '<linearGradient id="'+uid(id)+'" gradientUnits="userSpaceOnUse" x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'">'+c.map((color,i)=>'<stop offset="'+(i/(c.length-1))+'" stop-color="#'+color+'"/>').join('')+'</linearGradient>';
  };
  // Specular return changes with the facet's outward normal. The light strip
  // runs across the whole face, so adjacent coplanar triangles have no seam.
  const ramps=[
   [[0,293,0,29],'7d430c cf8a23 ffe283 fff0af db992d 9d5d0b cd8622 834711'],
   [[22,282,212,93],'ffed98 fffff0 f6bd4e fff2ad e59c25'],
   [[20,266,249,264],'db9227 ffe697 fffff2 fffff0 fff1b4 f8ba49 ffe89e'],
   [[26,274,194,80],'fff9c9 fffff9 fff0ad fffff2 f8c451'],
   [[0,289,0,30],'aa610d ffe87e fffff0 ffdfa3 eba128 ffe594 a86912 f9ba40'],
   [[70,296,203,32],'945009 efaf35 ffe98a c0780d 985406'],
   [[20,70,249,70],'7f4304 cb7912 ffe07b bc7610 8b4403 d79119 9e5909'],
   [[55,270,240,30],'975408 eba731 e89612 fff1a1 bd720a 753503']
  ];
  let styles=ramps.map(([p,colors],i)=>line('glint'+i,p,colors)).join('');
  const blueEnamel='193553 0d1c36 152e4b 07142b 102842';
  styles+=line('inlay',[18,290,210,33],porcelain?blueEnamel:'fff6d9 f5d18a fff0bc e5b867 fff1c4');
  if(!porcelain)styles+=line('blue',[18,290,210,33],blueEnamel);
  styles+=line('foot',[20,271,205,26],'b3791d 793e04 673008 4e2507 a66b17');
  const segment=(d,c,extra='')=>'<path d="'+d+'" fill="'+c+'" '+extra+'/>';
  const parts=mesh.map((obj,i)=>{
    const shape=i===12?art.group:art.numerals[i];
    const end=shape.indexOf('M',1);
    const outer=shape.slice(0,end),inner=shape.slice(end);
    const buckets=ramps.map(()=>'');
    for(const tri of obj.faces.slice(0,obj.bevels)){
      const [a,b,c]=tri.map(k=>obj.points[k]);
      const dx=(b[1]-a[1])*(c[2]-a[2])-(c[1]-a[1])*(b[2]-a[2]);
      const dy=(b[2]-a[2])*(c[0]-a[0])-(c[2]-a[2])*(b[0]-a[0]);
      const index=(8+Math.round(Math.atan2(dy,dx)*4/Math.PI))%8;
      buckets[index]+='M'+[a,b,c].map(p=>p[0]+' '+p[1]).join('L')+'Z';
    }
    const facets=buckets.map((d,j)=>d?segment(d,url('glint'+j),'stroke="'+url('glint'+j)+'" stroke-width="0.78" stroke-linejoin="round"'):'').join('');
    const sh=porcelain?'#422002':'#000308';
    const shade=[[8,-11,.11],[6,-9,.16],[5,-7,.24],[3,-6,.4]].map(([x,y,op])=>
       segment(outer,sh,'transform="translate('+x+' '+y+')" opacity="'+op+'"')).join('');
    const numeral=inlay=>shade+segment(outer,url('foot'),'transform="translate(2 -4)"')+
      segment(outer,'#d4992f','stroke="#794507" stroke-width="2" stroke-linejoin="round"')+
      segment(shape,'#d59723')+facets+
      segment(inner,inlay,'stroke="#a86613" stroke-width="0.94"')+
      segment(shape,'none','stroke="#ffdf7e" stroke-opacity=".66" stroke-width="0.82" stroke-linejoin="round"');
    if(i===12)return ref('sep',numeral('#08172e'));
    return ref('d'+i,numeral(url('inlay')))+(porcelain?'':ref('b'+i,numeral(url('blue'))));
  });
  return styles+parts.join('');
}
