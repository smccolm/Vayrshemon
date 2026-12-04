const library=JSON.parse(document.getElementById("library").textContent);
const $=id=>document.getElementById(id);
const svg=$("drawing"), ns="http://www.w3.org/2000/svg";
const docVersion="thimfora-outline/1";
let cp=112, version="adobe", loops=[], selected=[], tool="select", activeSide="outgoing";
let past=[], future=[], drag=null, pending=[], space=false, hover=null;
let zoom=1, fitZoom=1, tx=0, ty=0;
const drafts=new Map();
const rec=()=>library.glyphs[cp];
const current=()=>selected.length===1 ? loops[selected[0].ci]?.[selected[0].ni] : null;
const selectedAt=(ci,ni)=>selected.some(ref=>ref.ci===ci && ref.ni===ni);
const toScreen=p=>[p[0]*zoom+tx,ty-p[1]*zoom];
const toFont=p=>[(p[0]-tx)/zoom,(ty-p[1])/zoom];
const round=v=>Number(v.toFixed(3));
const status=msg=>{$("status").textContent=msg;};
const key=()=>docVersion+":"+cp+":"+version;

function versions(record) {
  const trials=[["06","06"],["05","05"],["04","04"]];
  return record.adobe?[["adobe","Original Adobe"],["silhouette","Original silhouette"],...trials]:trials;
}
function source(ver) {
  const raw=ver==="silhouette"?rec().silhouetteContours.map(i=>rec().adobe[i]):rec()[ver] || rec()["06"];
  return raw.map(loop=>loop.map(a=>({
    p:a.slice(0,2),incoming:a.slice(2,4),outgoing:a.slice(4,6),linked:Boolean(a[6])
  })));
}
function validLoops(value) {
  if (!Array.isArray(value) || value.length>1000) return false;
  let count=0;
  return value.every(loop=>Array.isArray(loop) && loop.length && (count+=loop.length)<=20000 &&
    loop.every(n=>n && typeof n.linked==="boolean" && ["p","incoming","outgoing"].every(k=>
      Array.isArray(n[k]) && n[k].length===2 && n[k].every(v=>Number.isFinite(v) && Math.abs(v)<=32767))));
}
function persist(message="Draft saved in this browser") {
  const data=JSON.stringify(loops);
  drafts.set(key(),data);
  try {localStorage.setItem(key(),data); status(message);}
  catch {status("Draft held in this tab · Save SVG to keep a copy");}
}
function snapshot() {return {loops:copy(loops),selected:copy(selected)};}
function commit(before) {
  if (JSON.stringify(before.loops)===JSON.stringify(loops)) return false;
  past.push(before); if (past.length>120) past.shift();
  future=[]; persist(); return true;
}
function historyStep(redo) {
  if (drag) return;
  if (pending.length) {
    if (!redo) pending.pop();
    render(); return;
  }
  const from=redo?future:past, to=redo?past:future;
  if (!from.length) return;
  to.push(snapshot());
  const state=from.pop(); loops=state.loops; selected=state.selected;
  persist(redo?"Edit redone":"Edit undone"); render();
}
function fit() {
  const [a,b,c,d]=bounds(loops.length?loops:source(version));
  const w=svg.clientWidth,h=svg.clientHeight;
  const top=Math.min(99,h*.19), bottom=Math.min(62,h*.13);
  fitZoom=Math.max(.04,Math.min(Math.max(60,w-100)/Math.max(50,c-a),Math.max(80,h-top-bottom)/Math.max(50,d-b),12));
  zoom=fitZoom; tx=w/2-(a+c)*zoom/2; ty=(top+h-bottom)/2+(b+d)*zoom/2;
  render();
}
function zoomAt(factor,p) {
  const anchor=toFont(p);
  zoom=Math.max(fitZoom*.12,Math.min(fitZoom*48,zoom*factor));
  tx=p[0]-anchor[0]*zoom; ty=p[1]+anchor[1]*zoom; render();
}
function loadGlyph(newCp,newVersion) {
  cp=Number(newCp);
  const available=versions(rec()), overlay=$("overlay").value;
  version=available.some(([id])=>id===newVersion)?newVersion:"06";
  for(const id of ["version","overlay"]) {
    $(id).replaceChildren();
    if(id==="overlay") $(id).append(new Option("None",""));
    for(const [value,label] of available) $(id).append(new Option(label,value));
  }
  $("overlay").value=available.some(([id])=>id===overlay)?overlay:"";
  $("glyph").value=String(cp); $("version").value=version;
  let saved=drafts.get(key());
  if (!saved) {try {saved=localStorage.getItem(key());} catch {}}
  loops=source(version);
  let restored=false;
  if (saved) {try {const value=JSON.parse(saved); if(validLoops(value)){loops=value;restored=true;}}catch {}}
  selected=[]; past=[]; future=[]; pending=[]; hover=null; drag=null;
  if(cp===110 && !restored) {
    const index=loops[0].findIndex(n=>Math.abs(n.p[1]-119)<1 && n.p[0]>=220);
    if(index>=0) selected=[{ci:0,ni:index}];
  }
  $("glyphTitle").textContent=rec().kind+" "+rec().name;
  $("sourceLabel").textContent=["adobe","silhouette"].includes(version)?"THIMFORA · ADOBE MASTER":"THIMFORA ENGRAVED";
  status(restored?"Local draft restored":$("version").selectedOptions[0].text+" · "+loops.flat().length+" anchors");
  fit();
}
function make(tag,attrs,parent=$("controls")) {
  const e=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs)) e.setAttribute(k,v);
  parent.append(e); return e;
}
function handles(n) {
  const p=toScreen(n.p);
  for(const side of ["incoming","outgoing"]) {
    const h=toScreen(n[side]), color=n.linked?"#0d9270":"#b35f30";
    make("line",{x1:p[0],y1:p[1],x2:h[0],y2:h[1],stroke:"#fff","stroke-width":3.2});
    make("line",{x1:p[0],y1:p[1],x2:h[0],y2:h[1],stroke:color,"stroke-width":1.4});
    make("circle",{cx:h[0],cy:h[1],r:4.3,fill:color,stroke:"#fff","stroke-width":1.5,"data-handle":side});
  }
}
function anchorDraw(node,selected) {
  const [x,y]=toScreen(node.p), size=selected?8:5.8;
  make("rect",{x:x-size/2,y:y-size/2,width:size,height:size,rx:node.linked?1.2:0,
    fill:selected?"#126c53":"#fff",stroke:selected?"#fff":"#34745a","stroke-width":selected?1.8:1.15});
}
function updateInspector() {
  const n=current(), show=Boolean(n)&&!pending.length;
  $("nodeFields").hidden=!show; $("empty").hidden=show;
  $("anchorId").textContent=show?(selected[0].ci+1)+" / "+(selected[0].ni+1):selected.length>1?selected.length+" selected":"";
  $("empty").textContent=selected.length>1?"Drag a selected anchor or use the arrow keys to move the group.":"Select an anchor on the outline.";
  $("remove").disabled=!selected.length || Boolean(pending.length); $("undo").disabled=!past.length && !pending.length;
  $("redo").disabled=!future.length || Boolean(pending.length);
  if(!show)return;
  const set=(id,v)=>{if(document.activeElement!==$(id)) $(id).value=round(v);};
  set("posX",n.p[0]);set("posY",n.p[1]);
  for (const [prefix,side] of [["in","incoming"],["out","outgoing"]]) {
    const h=n[side];
    set(prefix+"Len",dist(n.p,h));set(prefix+"Ang",Math.atan2(h[1]-n.p[1],h[0]-n.p[0])*180/Math.PI);
  }
  $("link").setAttribute("aria-pressed",String(n.linked));$("unlink").setAttribute("aria-pressed",String(!n.linked));
}
function render() {
  const world=$("world"), show=$("showNodes").checked, overlay=$("overlay").value;
  world.setAttribute("transform","translate("+tx+" "+ty+") scale("+zoom+" "+(-zoom)+")");
  $("ink").setAttribute("d",pathData(loops));
  $("ink").setAttribute("fill-rule",version==="adobe"?"evenodd":"nonzero");
  $("reference").setAttribute("d",overlay?pathData(source(overlay)):"");
  $("draftPath").setAttribute("d",pending.length?pathData([pending],false):"");
  const [left,top]=toFont([0,0]), [right,bottom]=toFont([svg.clientWidth,svg.clientHeight]);
  $("guides").setAttribute("d",$("showGrid").checked?
    "M "+left+" 0 H "+right+" M 0 "+bottom+" V "+top+" M "+rec().advance+" "+bottom+" V "+top:"");
  let step=25*zoom;
  while(step<14)step*=2; while(step>48)step/=2;
  const grid=$("gridPattern");grid.setAttribute("width",step);grid.setAttribute("height",step);
  grid.setAttribute("x",tx%step);grid.setAttribute("y",ty%step);
  $("grid").style.display=$("showGrid").checked?"":"none";
  $("controls").replaceChildren();
  if(show) {
    if(current() && !pending.length) handles(current());
    for(const [ci,loop] of loops.entries()) for(const [ni,n] of loop.entries())
      anchorDraw(n,selectedAt(ci,ni) && !pending.length);
  }
  const box=$("marquee");
  box.setAttribute("visibility",drag?.type==="marquee"?"visible":"hidden");
  if(drag?.type==="marquee") {
    const [x,y]=drag.s,[u,v]=drag.end;
    box.setAttribute("x",Math.min(x,u));box.setAttribute("y",Math.min(y,v));
    box.setAttribute("width",Math.abs(x-u));box.setAttribute("height",Math.abs(y-v));
  }
  if(pending.length) {handles(pending.at(-1));pending.forEach((n,i)=>anchorDraw(n,i===0));}
  if(hover && tool==="pen" && !drag && !pending.length) {
    const [x,y]=toScreen(hover.p);
    make("circle",{cx:x,cy:y,r:5.5,fill:"#ccebd5",stroke:"#0c7958","stroke-width":1.5});
  }
  $("zoom").value=Math.round(100*zoom/fitZoom)+"%";
  svg.style.cursor=drag?.type==="pan"?"grabbing":space||tool==="hand"?"grab":tool==="pen"?"crosshair":"default";
  updateInspector();
}
function hitTest(p) {
  if (!$("showNodes").checked) return null;
  let best=null;
  function consider(point,type,ci,ni,side) {
    const d=dist(point,p)*zoom;
    if(d<=8 && (!best || d<best.d)) best={type,ci,ni,side,d};
  }
  if(current()) {
    const n=current();
    for(const side of ["incoming","outgoing"])
      if(dist(n.p,n[side])*zoom>2) consider(n[side],"handle",selected[0].ci,selected[0].ni,side);
  }
  loops.forEach((loop,ci)=>loop.forEach((n,ni)=>consider(n.p,"node",ci,ni)));
  return best;
}
function removeSelected() {
  if(!selected.length)return;
  const before=snapshot(), last=selected[0], single=selected.length===1;
  for(const {ci,ni} of [...selected].sort((a,b)=>b.ci-a.ci || b.ni-a.ni)) deleteAnchor(loops[ci],ni);
  const remaining=loops[last.ci].length;
  loops=loops.filter(loop=>loop.length);
  selected=single && remaining?[{ci:last.ci,ni:last.ni%remaining}]:[];
  commit(before);hover=null; render();
}
function setTool(value) {
  if(pending.length && value!=="pen"){pending=[];status("Unclosed contour discarded");}
  tool=value;hover=null;
  for(const t of ["select","pen","hand"]) $(t+"Tool").setAttribute("aria-pressed",String(t===tool));
  $("guide").textContent={
    select:"Drag from empty space to box-select anchors. Shift-drag to add a box or Shift-click to toggle one anchor. Drag any selected anchor to move the group.",
    pen:"Click an edge to insert an anchor or an anchor to delete it. Click or drag on blank space to start a contour. Click its first anchor to close.",
    hand:"Drag the canvas to pan. Press F to fit the outline."
  }[tool];
  if(tool==="pen")$("showNodes").checked=true;
  render();
}
function localPoint(e) {
  const box=svg.getBoundingClientRect();return [e.clientX-box.left,e.clientY-box.top];
}
function pointerDown(e) {
  if(drag || ![0,1].includes(e.button))return;
  e.preventDefault(); svg.focus({preventScroll:true});
  const s=localPoint(e), p=toFont(s);
  svg.setPointerCapture(e.pointerId); hover=null;
  if(e.button===1 || tool==="hand" || space) {
    drag={type:"pan",id:e.pointerId,s,x:tx,y:ty};render();return;
  }
  if(pending.length) {
    if(pending.length>=2 && dist(p,pending[0].p)*zoom<10) {
      const before=snapshot(); loops.push(pending);pending=[];selected=[{ci:loops.length-1,ni:0}];
      commit(before);render();return;
    }
    addDraft(p,s,e.pointerId);return;
  }
  const hit=hitTest(p);
  if(hit) {
    const ref={ci:hit.ci,ni:hit.ni}, wasSelected=selectedAt(hit.ci,hit.ni);
    if(tool==="select" && hit.type==="node" && e.shiftKey) {
      if(wasSelected) {
        selected=selected.filter(n=>n.ci!==hit.ci || n.ni!==hit.ni);render();return;
      }
      selected=[...selected,ref];
    } else if(tool==="pen" || !wasSelected || hit.type==="handle" || e.altKey) selected=[ref];
    if(tool==="pen" && hit.type==="node" && !e.altKey) {removeSelected();return;}
    const n=loops[ref.ci][ref.ni], side=hit.side || "outgoing";
    activeSide=side;
    drag={type:hit.type==="node"&&e.altKey?"pull":hit.type,side,id:e.pointerId,s,
      start:p,initial:copy(n),before:snapshot(),sever:e.altKey,
      collapse:wasSelected && selected.length>1 && !e.shiftKey?ref:null,moved:false};
    render();return;
  }
  if(tool==="pen") {
    const near=nearestSegment(loops,p);
    if(near && near.d*zoom<=13) {
      const before=snapshot();insertAnchor(loops[near.ci],near.ni,near.t);
      selected=[{ci:near.ci,ni:near.ni+1}];commit(before);render();
    } else addDraft(p,s,e.pointerId);
    return;
  }
  const initial=selected;
  selected=e.shiftKey?initial:[];
  if($("showNodes").checked)
    drag={type:"marquee",id:e.pointerId,s,end:s,initial,keep:e.shiftKey?initial:[]};
  render();
}
function selectInBox(s) {
  drag.end=s;
  const [x,y]=drag.s,[u,v]=s;
  selected=[...drag.keep];
  loops.forEach((loop,ci)=>loop.forEach((node,ni)=>{
    const [px,py]=toScreen(node.p);
    if(px>=Math.min(x,u) && px<=Math.max(x,u) && py>=Math.min(y,v) && py<=Math.max(y,v) &&
       !selectedAt(ci,ni)) selected.push({ci,ni});
  }));
}
function translateSelection(from,dx,dy) {
  for(const {ci,ni} of selected) {
    const base=from[ci][ni].p;
    moveAnchor(loops[ci][ni],[base[0]+dx,base[1]+dy]);
  }
}
function addDraft(p,s,id) {
  pending.push({p,incoming:[...p],outgoing:[...p],linked:true});
  drag={type:"draft",id,s};status("Click the first anchor to close · Esc to cancel");render();
}
function pointerMove(e) {
  const s=localPoint(e), p=toFont(s);
  $("cursor").textContent="X "+Math.round(p[0])+"   Y "+Math.round(p[1]);
  if(!drag) {
    if(tool==="pen" && !pending.length) {
      const near=hitTest(p)?null:nearestSegment(loops,p);
      hover=near && near.d*zoom<=13?near:null;render();
    }
    return;
  }
  if(drag.id!==e.pointerId)return;
  if(drag.type==="pan") {tx=drag.x+s[0]-drag.s[0];ty=drag.y+s[1]-drag.s[1];}
  else if(drag.type==="marquee") selectInBox(s);
  else if(drag.type==="draft") {
    const n=pending.at(-1); if(dist(s,drag.s)>2){n.outgoing=p;n.incoming=reflect(n.p,p);}
  } else {
    const n=current(), o=drag.initial;
    if(drag.type==="node") {
      if(dist(s,drag.s)>.1) drag.moved=true;
      if(drag.moved) translateSelection(drag.before.loops,p[0]-drag.start[0],p[1]-drag.start[1]);
    }
    else if(drag.type==="pull") {n.linked=true;n.outgoing=p;n.incoming=reflect(n.p,p);}
    else {
      const target=[o[drag.side][0]+p[0]-drag.start[0],o[drag.side][1]+p[1]-drag.start[1]];
      if(e.altKey || drag.sever) n.linked=false;
      setHandle(n,drag.side,target);
    }
  }
  render();
}
function stopDrag(e,cancel=false) {
  if(!drag || (e && e.pointerId!==drag.id))return;
  if(!cancel && e && drag.type==="marquee") selectInBox(localPoint(e));
  const d=drag;drag=null;
  if(cancel && d.before) {loops=d.before.loops;selected=d.before.selected;}
  else if(cancel && d.type==="marquee") selected=d.initial;
  else if(cancel && d.type==="draft") pending.pop();
  else if(d.before) {
    if(d.collapse && !d.moved) selected=[d.collapse];
    commit(d.before);
  }
  if(svg.hasPointerCapture(d.id))svg.releasePointerCapture(d.id);
  render();
}
svg.onpointerdown=pointerDown;svg.onpointermove=pointerMove;
svg.onpointerup=e=>stopDrag(e);svg.onpointercancel=e=>stopDrag(e,true);
svg.onlostpointercapture=e=>stopDrag(e,true);
svg.onpointerleave=()=>{if(!drag){hover=null;$("cursor").textContent="";render();}};
svg.addEventListener("wheel",e=>{e.preventDefault();zoomAt(Math.exp(-Math.max(-250,Math.min(250,e.deltaY))*.002),localPoint(e));},{passive:false});

function linkHandles(linked) {
  const n=current(); if(!n || n.linked===linked)return;
  const before=snapshot(); n.linked=linked;
  if(linked) {
    const other=activeSide==="incoming"?"outgoing":"incoming";
    const side=dist(n.p,n[activeSide])>1e-9?activeSide:other;
    setHandle(n,side,n[side]);
  }
  commit(before); render();
}
function numberEdit(id,action) {
  $(id).onchange=()=>{
    const v=$(id).valueAsNumber, n=current();
    if(n && Number.isFinite(v) && $(id).validity.valid) {
      const before=snapshot(); action(n,v);
      if(validLoops(loops)) commit(before); else loops=before.loops;
    }
    $(id).blur();render();
  };
  $(id).onkeydown=e=>{if(e.key==="Enter")$(id).blur();};
}
numberEdit("posX",(n,v)=>moveAnchor(n,[v,n.p[1]]));
numberEdit("posY",(n,v)=>moveAnchor(n,[n.p[0],v]));
for(const [prefix,side] of [["in","incoming"],["out","outgoing"]]) {
  for(const field of ["Len","Ang"]) numberEdit(prefix+field,(n,v)=>{
    const h=n[side], other=n[side==="incoming"?"outgoing":"incoming"];
    const length=field==="Len"?v:dist(n.p,h);
    let angle=field==="Ang"?v*Math.PI/180:Math.atan2(h[1]-n.p[1],h[0]-n.p[0]);
    if(field==="Len" && dist(n.p,h)<1e-9 && n.linked && dist(n.p,other)>0)
      angle=Math.atan2(n.p[1]-other[1],n.p[0]-other[0]);
    activeSide=side;
    setHandle(n,side,[n.p[0]+length*Math.cos(angle),n.p[1]+length*Math.sin(angle)]);
  });
}
function exportEdit() {
  if(pending.length) {status("Close the new contour or press Esc before saving");return;}
  const model={format:docVersion,codepoint:cp,sourceTrial:version,unitsPerEm:library.upem,advance:rec().advance,contours:loops};
  const [a,b,c,d]=bounds(loops), margin=3;
  const view=[a-margin,-d-margin,c-a+2*margin,d-b+2*margin].join(" ");
  const xml='<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+view+'">\n'+
    '<metadata id="thimfora-edit">'+JSON.stringify(model)+'</metadata>\n'+
    '<path transform="scale(1 -1)" fill="#000" fill-rule="'+(version==="adobe"?"evenodd":"nonzero")+'" d="'+pathData(loops)+'"/>\n</svg>\n';
  const url=URL.createObjectURL(new Blob([xml],{type:"image/svg+xml;charset=utf-8"}));
  const aTag=document.createElement("a");aTag.href=url;
  aTag.download="Thimfora "+version+" - "+rec().kind+" "+rec().name.replace(/[^\p{L}\p{N} -]/gu,"")+" - U+"+cp.toString(16).toUpperCase().padStart(4,"0")+".svg";
  document.body.append(aTag);aTag.click();aTag.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  status("SVG exported with editable handles");
}
async function openEdit(file) {
  if(!file)return;
  try {
    if(file.size>12*1024*1024)throw Error("Edit is too large");
    const xml=new DOMParser().parseFromString(await file.text(),"image/svg+xml");
    const meta=xml.querySelector("metadata[id='thimfora-edit']");
    if(!meta || xml.querySelector("parsererror"))throw Error("Choose an SVG saved by this editor");
    const m=JSON.parse(meta.textContent);
    if(m.format!==docVersion || !Number.isInteger(m.codepoint) || !library.glyphs[m.codepoint] ||
       !versions(library.glyphs[m.codepoint]).some(([id])=>id===m.sourceTrial) || m.unitsPerEm!==library.upem ||
       !validLoops(m.contours)) throw Error("This file does not contain a valid Thimfora outline");
    if(m.codepoint!==cp || m.sourceTrial!==version)loadGlyph(m.codepoint,m.sourceTrial);
    const before=snapshot();loops=m.contours;selected=[];pending=[];hover=null;
    commit(before);fit();status("Opened "+file.name);
  } catch(err){status(err.message);}
}
$("file").onchange=async e=>{await openEdit(e.target.files[0]);e.target.value="";};
$("open").onclick=()=>$("file").click();$("save").onclick=exportEdit;
$("link").onclick=()=>linkHandles(true);$("unlink").onclick=()=>linkHandles(false);
$("remove").onclick=removeSelected;$("undo").onclick=()=>historyStep(false);$("redo").onclick=()=>historyStep(true);
for (const t of ["select","pen","hand"]) $(t+"Tool").onclick=()=>setTool(t);
$("fit").onclick=fit;
for(const [id,factor] of [["minus",.8],["plus",1.25]])
  $(id).onclick=()=>zoomAt(factor,[svg.clientWidth/2,svg.clientHeight/2]);
for(const id of ["showGrid","showNodes","overlay"])$(id).onchange=render;
$("glyph").onchange=e=>loadGlyph(Number(e.target.value),version);
$("version").onchange=e=>loadGlyph(cp,e.target.value);
document.addEventListener("keydown",e=>{
  const typing=e.target.matches("input,select,textarea,[contenteditable=true]");
  const k=e.key.toLowerCase(), mod=e.ctrlKey || e.metaKey;
  if(mod && k==="s"){e.preventDefault();exportEdit();return;}
  if(typing)return;
  if(mod && (k==="z" || k==="y")){e.preventDefault();historyStep(k==="y" || e.shiftKey);return;}
  if(mod && k==="a" && !drag && !pending.length) {
    e.preventDefault();selected=loops.flatMap((loop,ci)=>loop.map((_,ni)=>({ci,ni})));
    $("showNodes").checked=true;render();return;
  }
  if(mod)return;
  if(k==="escape"){
    if(drag){stopDrag(null,true);return;}
    if(pending.length){pending=[];status("Unclosed contour discarded");}
    else selected=[];
    render();return;
  }
  if(k===" " && e.target.tagName!=="BUTTON"){e.preventDefault();space=true;render();return;}
  if(drag)return;
  if(k==="delete" || k==="backspace"){
    e.preventDefault();if(pending.length){pending.pop();render();}else removeSelected();return;
  }
  if(k==="v")setTool("select");else if(k==="p")setTool("pen");else if(k==="h")setTool("hand");
  else if(k==="f")fit();
  else if(k.startsWith("arrow") && selected.length && !pending.length) {
    e.preventDefault();
    const before=snapshot(), step=e.shiftKey?10:1;
    const dx=k==="arrowleft"?-step:k==="arrowright"?step:0;
    const dy=k==="arrowdown"?-step:k==="arrowup"?step:0;
    translateSelection(before.loops,dx,dy);commit(before);render();
  }
});
window.addEventListener("keyup",e=>{if(e.key===" "){space=false;render();}});
window.addEventListener("blur",()=>{space=false;if(drag)stopDrag(null,true);});
for(const kind of ["Lowercase","Uppercase","Unta","Punctuation"]) {
  const group=document.createElement("optgroup");group.label=kind;
  const items=Object.entries(library.glyphs).filter(([,r])=>r.kind===kind);
  if(kind!=="Unta")items.sort((a,b)=>a[1].name.localeCompare(b[1].name));
  else items.sort((a,b)=>parseInt(a[1].name)-parseInt(b[1].name));
  for(const [code,r] of items)group.append(new Option(kind+" "+r.name,code));
  $("glyph").append(group);
}
loadGlyph(cp,version);setTool("select");
let lastSize=[svg.clientWidth,svg.clientHeight];
new ResizeObserver(()=>{
  const next=[svg.clientWidth,svg.clientHeight];
  if(next[0]!==lastSize[0] || next[1]!==lastSize[1]) {
    tx+=(next[0]-lastSize[0])/2;ty+=(next[1]-lastSize[1])/2;lastSize=next;render();
  }
}).observe(svg);
