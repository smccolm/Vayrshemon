const {chromium}=require('playwright');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try{
   const p=await b.newPage({viewport:{width:1440,height:1200}});
   await p.setContent('<style>*{margin:0}svg{display:block;background:linear-gradient(140deg,#8da1b1,#47627a 75%,#7896ae)}</style><svg viewBox="0 0 1440 1200" width="1440" height="1200"></svg>');
   await p.addScriptTag({path:'clock-core.js'});
   await p.evaluate(()=>{
     const board=document.querySelector('svg');
     let out='<defs>'+[0,1].map(k=>cutGold(DieSet,DialArt,!k,id=>'d'+k+'-'+id)).join('')+'</defs>';
     for(let i=0;i<13;i++){
       const x=i===12?720:225+330*(i%4), y=i===12?1059:231+339*Math.floor(i/4);
       const id='d'+(i<6?0:1)+'-'+(i===12?'sep':'d'+i);
       out+='<use transform="translate('+x+' '+y+') scale(1.08 -1.08) translate('+(i===12?'-63 -47.5':'-134.5 -159')+')" href="#'+id+'"/>';
     }
     board.innerHTML=out;
   });
   await p.screenshot({path:'relief-final.png'});
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
