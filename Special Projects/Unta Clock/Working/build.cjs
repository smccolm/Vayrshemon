const fs=require('node:fs');
const read=name=>fs.readFileSync(name,'utf8');
const astro='const Ephemeris=(()=>{const module={exports:{}},exports=module.exports;\n'+read('astronomy.browser.min.js')+'\nreturn module.exports;})();';
const {numerals,group}=JSON.parse(read('outlines.js').split(' = ')[1].trim().slice(0,-1));
const base=[astro,'const DialArt='+JSON.stringify({numerals,group})+';','const DieSet='+read('relief.json')+';',read('phase.js'),read('metal.js'),read('bridge.js'),read('faces.js')].join('\n')+'\n';
fs.writeFileSync('clock-core.js',base);
fs.writeFileSync('../Unta clocks.html',read('gallery.html').replace('/* SOURCE */',()=>base+read('snapshot.js')));
if(process.argv[2]){
  const source=read('carousel.html').replace('/* SOURCE */',()=>base);
  if(source.includes('\\"') || source.includes('\\n') || Buffer.byteLength(source)>999999)throw Error('Unexpected escaped text or oversized fragment');
  fs.writeFileSync(process.argv[2],source);
}
