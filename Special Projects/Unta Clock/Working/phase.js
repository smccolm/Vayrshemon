// Both faces use one geocentric instant. The viewing plane has celestial north up.
function lunarReading(date) {
  const t=Ephemeris.MakeTime(date);
  const k=Ephemeris.Illumination('Moon',t).phase_fraction;
  const phase=Ephemeris.MoonPhase(t);
  // Project the Sun onto the Moon's tangent plane in equatorial coordinates of date.
  const matrix=Ephemeris.Rotation_EQJ_EQD(t);
  const pos=name=>Ephemeris.RotateVector(matrix,Ephemeris.GeoVector(name,t,true));
  const m=pos('Moon'),s=pos('Sun');
  const r=Math.hypot(m.x,m.y), len=Math.hypot(r,m.z);
  const east=(m.x*s.y-m.y*s.x)/r;
  const north=(s.z*r-m.z*(s.x*m.x+s.y*m.y)/r)/len;
  const tilt=Math.atan2(-north,-east)*180/Math.PI;
  const names=['New moon','Waxing crescent','First quarter','Waxing gibbous','Full moon','Waning gibbous','Last quarter','Waning crescent'];
  const quarter=Math.round(phase/90);
  const stage=Math.abs(phase-90*quarter)<1?2*quarter%8:2*Math.floor(phase/90)+1;
  const label=names[stage]+' · '+(k*100).toFixed(1)+'% lit';
  const rx=60*Math.abs(1-2*k);
  const limb='M0 -60A60 60 0 0 1 0 60';
  const curve=rx<0.00001?'L0 -60':'A'+rx.toFixed(6)+' 60 0 0 '+(k<.5?'0':'1')+' 0 -60';
  return {k,phase,tilt,label,lit:limb+curve+'Z',utc:date.toISOString()};
}
function dateKey(d){
  return [String(d.getFullYear()).padStart(4,'0'),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
}
function localSecond(d){return d.getHours()*3600+d.getMinutes()*60+d.getSeconds()}
function atSecond(yyyyMMdd,t){
  const d=new Date(yyyyMMdd+'T00:00:00');
  d.setHours(0,0,t,0);
  return d;
}
function civilText(t){return [Math.floor(t/3600),Math.floor(t/60)%60,t%60].map(n=>String(n).padStart(2,'0')).join(':')}
