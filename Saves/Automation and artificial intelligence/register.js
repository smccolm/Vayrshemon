/* Shared by the three offline reference catalogues and the standalone reader. */
const automation = (() => {
  const data = window.automationData;
  const kind = document.currentScript.dataset.reference;
  const entries = data.entries;
  const escape = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;"}[c]));
  const foldText = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  const link = (url,label) => '<a href="'+escape(url)+'">'+escape(label)+'</a>';
  const word = (id,name) => link("#word-"+id,name);
  const local = kind === "reader";
  const prefix = local ? "" : data.base;
  const byKey = new Map(entries.map((e,i) => [e.key,i]));
  const links = items => items.join(" &nbsp;·&nbsp; ");
  const native = form => '<div class="thimfora">'+escape(form)+'</div>';
  const names = ["Four-column manuscript", "Letter manuscript", "Duplex PDF"];
  const pageLinks = e => links(data.files.map((file,i) => {
    const p = e && e.locations[["progressive","letter","pdf"][i]];
    return link(prefix+file+(p && i===2?"#page="+p:""),names[i]+(p?" · p. "+p:""));
  }));
  const dictionaryLinks = e => links(Object.keys(data.paths).map(k => link(data.paths[k]+
    "#word-"+data.ids[k][byKey.get(e.key)], {dictionary:"Dictionary",thesaurus:"Thesaurus",reciprocal:"Reciprocal vocabulary"}[k])));
  function example(x) {
    return '<blockquote>'+native(x.text)+'<em>'+escape(x.roman)+'</em><br><span class="gloss">'+
      escape(x.gloss)+'</span><br>'+escape(x.english)+'</blockquote>';
  }
  function body(e) {
    return native(e.form)+'<h2>'+escape(e.roman)+'</h2><p><strong>'+escape(e.label)+
      '</strong> &nbsp;·&nbsp; noun &nbsp;·&nbsp; '+escape(e.derivationGloss)+'</p>'+
      native(e.definition.text)+'<em>'+escape(e.definition.roman)+'</em><p>'+escape(e.meaning)+'</p>'+
      example(e.example)+'<p>'+escape(e.usage)+'</p><details><summary>Construction, pronunciation and sources</summary><p>'+
      escape(e.definition.gloss)+'</p><p>Chart reading &nbsp; /'+escape(e.phones)+'/</p><p>'+
      escape(e.references.join(". "))+'</p></details>';
  }
  if (local) {
    const at = id => document.getElementById(id);
    at("books").innerHTML=pageLinks();
    at("topics").innerHTML=links(entries.map(e => link("#"+e.key,e.label)));
    at("readings").innerHTML=entries.map(e => '<article id="'+e.key+'">'+body(e)+
      '<nav>'+dictionaryLinks(e)+'</nav></article>').join("");
    at("rules").innerHTML=data.rules.map(rule => "<li>"+escape(rule)+"</li>").join("");
    at("gate").href=data.paths.dictionary+"#word-"+data.neighbours.dictionary.automation.find(
      ([,name]) => name.startsWith("daral "))[0];
    return;
  }

  const ids = data.ids[kind];
  const inverse = new Map(), exact = new Map();
  const neighbours = data.neighbours[kind];
  const thesaurus = kind==="thesaurus";
  const reciprocal = kind==="reciprocal";
  const index = reciprocal ? window.words : window.referenceWords;
  for (const [i,e] of entries.entries()) {
    const id = ids[i];
    const aliases = [e.label,...e.aliases,e.roman,e.form,e.roman.replaceAll("’","'")];
    for (const a of e.aliases) if (a.includes("+")) aliases.push(a.replaceAll(" ",""));
    const search = aliases.join(" ");
    exact.set(id,new Set(aliases.map(foldText)));
    if (reciprocal && index.length!==id) throw Error("Rebuild the supplement after updating the reciprocal catalogue.");
    index.push(reciprocal ?
      [e.roman,e.label,e.form,"individual supplement",e.pos,e.label,id,"automation",search,e.meaning] :
      [id,e.form,e.roman,e.label,null,thesaurus?[data.group]:[],search+" "+e.meaning]);
    for (const [neighbour] of neighbours[e.key]) {
      if (!inverse.has(neighbour)) inverse.set(neighbour,[]);
      inverse.get(neighbour).push(word(id,e.roman)+" · "+escape(e.label));
    }
  }
  if (reciprocal) {
    const edges=entries.reduce((n,e) => n+neighbours[e.key].length+e.related.length/2,0);
    window.summary+=" · Supplement adds "+entries.length+" headwords and "+edges+" two-way connections";
  }
  if (thesaurus) window.referenceGroups[data.group]=[data.choice,null,ids];
  function show(id,elem) {
    const i=ids.indexOf(id);
    if (i<0) return false;
    const e=entries[i];
    let html=body(e);
    const others=entries.filter(item => item!==e && (thesaurus || e.related.includes(item.key)));
    if (thesaurus) {
      html+="<section><h3>"+escape(data.choice)+"</h3>"+others.map(item =>
        "<h4>"+word(ids[byKey.get(item.key)],item.roman)+" · "+escape(item.label)+"</h4><p>"+
        escape(item.usage)+"</p>"+example(item.example)).join("")+"</section>";
    } else {
      html+="<p>Related words &nbsp; "+links(others.map(item => word(ids[byKey.get(item.key)],item.roman)))+"</p>";
    }
    html+='<p>Compare &nbsp; '+links(neighbours[e.key].map(([n,name]) => word(n,name)))+'</p><nav>'+
      link(data.base+"Open%20the%20supplement.html#"+e.key,"Read the supplement")+"</nav><p>"+pageLinks(e)+"</p>";
    if (reciprocal) {
      html='<nav class="vol">'+word(id-1,"Previous word")+(i<entries.length-1?word(id+1,"Next word"):"")+"</nav>"+html;
      document.title=e.roman+" · Vayrshemon";
    }
    elem.innerHTML='<div class="automation">'+html+'</div>';
    return true;
  }
  return {
    exact: (id,s) => exact.get(id)?.has(s),
    show,
    backlinks: id => inverse.has(id) ? "<section><h3>"+escape(data.title)+"</h3><p>"+links(inverse.get(id))+"</p></section>" : ""
  };
})();
