/* Expand SVG references in still artwork for editors without SVG 2 or custom properties. */
function nativeSnapshot(svg){
  const result=svg.cloneNode(true);
  const ids=new Map([...result.querySelectorAll('defs>g')].map(n=>[n.id,n]));
  for(const use of result.querySelectorAll('use')){
    const source=ids.get(use.getAttribute('href').slice(1)).cloneNode(true);
    source.removeAttribute('id');
    source.setAttribute('transform','translate('+(use.getAttribute('x')||0)+' 0)');
    const holder=use.parentNode;
    for (const item of source.querySelectorAll('[fill]')){
      const fill=item.getAttribute('fill');
      if(fill==='var(--edge)' || fill==='var(--core)')item.setAttribute('fill',holder.style.getPropertyValue(fill.slice(4,-1)));
      if(fill==='currentColor')item.setAttribute('fill',holder.getAttribute('color'));
    }
    use.replaceWith(source);
  }
  ids.forEach(node=>node.remove());
  for(const item of result.querySelectorAll('g[style]')) {
    if(item.style.display==='none')item.remove();
    else item.removeAttribute('style');
  }
  for(const item of result.querySelectorAll('[fill],[stroke]')){
    for(const attr of ['fill','stroke']){
      const val=item.getAttribute(attr);
      if(val?.startsWith('var(--dial-accent,'))item.setAttribute(attr,val.split(',')[1].slice(0,-1));
    }
  }
  return new XMLSerializer().serializeToString(result);
}
