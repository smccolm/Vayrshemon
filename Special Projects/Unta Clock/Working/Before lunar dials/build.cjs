const fs=require('node:fs');
const read=name=>fs.readFileSync(name,'utf8');
const base=read('outlines.js')+'\n'+read('faces.js')+'\n';
fs.writeFileSync('../Unta clocks.html',read('gallery.html').replace('/* SOURCE */',()=>base+read('snapshot.js')));
if(process.argv[2]){
  const source=read('carousel.html').replace('/* SOURCE */',()=>base);
  if(source.includes('\\"') || source.includes('\\n') || Buffer.byteLength(source)>999999)throw Error('Unexpected escaped text or oversized fragment');
  fs.writeFileSync(process.argv[2],source);
}
