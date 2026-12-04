"use strict";
const mix = (a,b,t) => [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t];
const dist = (a,b) => Math.hypot(b[0]-a[0], b[1]-a[1]);
const reflect = (p,h) => [2*p[0]-h[0], 2*p[1]-h[1]];
const copy = value => JSON.parse(JSON.stringify(value));

function cubic(a,b,t) {
  const l = mix(a.p,a.outgoing,t), m = mix(a.outgoing,b.incoming,t), r = mix(b.incoming,b.p,t);
  return mix(mix(l,m,t),mix(m,r,t),t);
}

function nearestSegment(loops, point) {
  let best = null;
  loops.forEach((loop,ci) => loop.forEach((a,ni) => {
    const b = loop[(ni+1)%loop.length];
    let t = 0, error = Infinity;
    for (let j=0;j<=24;j++) {
      const d = dist(cubic(a,b,j/24),point);
      if (d < error) { error=d; t=j/24; }
    }
    let l = Math.max(0,t-1/24), r = Math.min(1,t+1/24);
    for (let j=0;j<20;j++) {
      const u = (2*l+r)/3, v = (l+2*r)/3;
      if (dist(cubic(a,b,u),point)<dist(cubic(a,b,v),point)) r=v; else l=u;
    }
    t=(l+r)/2;
    const p=cubic(a,b,t), d=dist(p,point);
    if (!best || d<best.d) best={ci,ni,t,p,d};
  }));
  return best;
}

function insertAnchor(loop,index,t) {
  const a=loop[index], b=loop[(index+1)%loop.length];
  const l=mix(a.p,a.outgoing,t), m=mix(a.outgoing,b.incoming,t), r=mix(b.incoming,b.p,t);
  const incoming=mix(l,m,t), outgoing=mix(m,r,t);
  a.outgoing=l;
  b.incoming=r;
  loop.splice(index+1,0,{p:mix(incoming,outgoing,t),incoming,outgoing,linked:true});
}

function deleteAnchor(loop,index) {
  // Recover the parent cubic exactly if its two pieces still make one curve.
  if (loop.length>2) {
    const anchor=loop[index], a=loop[(index+loop.length-1)%loop.length], b=loop[(index+1)%loop.length];
    const left=dist(anchor.p,anchor.incoming), right=dist(anchor.p,anchor.outgoing);
    const t=left/(left+right);
    if (t>1e-8 && t<1-1e-8) {
      const outerA=mix(a.p,a.outgoing,1/t), outerB=mix(b.p,b.incoming,1/(1-t));
      const middle=mix(outerA,outerB,t);
      if (dist(mix(a.outgoing,middle,t),anchor.incoming)<1e-6 &&
          dist(mix(middle,b.incoming,t),anchor.outgoing)<1e-6 &&
          dist(mix(anchor.incoming,anchor.outgoing,t),anchor.p)<1e-6) {
        a.outgoing=outerA;
        b.incoming=outerB;
      }
    }
  }
  loop.splice(index,1);
}

function moveAnchor(node,p) {
  const dx=p[0]-node.p[0], dy=p[1]-node.p[1];
  for (const key of ["p","incoming","outgoing"]) node[key]=[node[key][0]+dx,node[key][1]+dy];
}

function setHandle(node,side,p) {
  const other=side==="incoming"?"outgoing":"incoming";
  const length=dist(node.p,p);
  if (node.linked && length>1e-9) {
    node[other]=mix(node.p,p,-dist(node.p,node[other])/length);
  }
  node[side]=p;
}

function pathData(loops,closed=true) {
  const point=p=>p.join(" ");
  return loops.filter(loop=>loop.length).map(loop=>{
    let d="M "+point(loop[0].p);
    const count=closed?loop.length:loop.length-1;
    for (let i=0;i<count;i++) {
      const a=loop[i], b=loop[(i+1)%loop.length];
      d+=" C "+point(a.outgoing)+" "+point(b.incoming)+" "+point(b.p);
    }
    return closed?d+" Z":d;
  }).join(" ");
}

function bounds(loops) {
  let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
  for (const loop of loops) for (const n of loop) for (const p of [n.p,n.incoming,n.outgoing]) {
    x0=Math.min(x0,p[0]); x1=Math.max(x1,p[0]); y0=Math.min(y0,p[1]); y1=Math.max(y1,p[1]);
  }
  return Number.isFinite(x0)?[x0,y0,x1,y1]:[0,0,300,400];
}
