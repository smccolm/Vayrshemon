const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const browserPath='C:/Users/Naraphim/.cache/puppeteer/chrome-headless-shell/win64-152.0.7977.75/chrome-headless-shell-win64/chrome-headless-shell.exe';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:browserPath});
 try{
   const q=await b.newPage({viewport:{width:1200,height:1300},deviceScaleFactor:2});
   await q.goto(pathToFileURL('sheet.html').href);
   await q.screenshot({path:'../Unta clock faces.png',fullPage:true});
   const p=await b.newPage({viewport:{width:720,height:1300}});
   await p.setContent('<style>body{margin:0}svg{display:block}</style>');
   await p.addScriptTag({path:'outlines.js'});
   await p.evaluate(()=>{
     document.body.innerHTML='<svg width="720" height="385"><g transform="translate(65 240) scale(0.5 -0.5)">'+UntaPaths.signature.map((d,i)=>'<path transform="translate('+UntaPaths.origins[i]+' 0)" d="'+d+'"/>').join('')+'</g></svg>'+
       UntaPaths.numerals.map((d,i)=>'<svg width="92" height="75"><path transform="translate(12 68) scale(.222222 -0.222222)" d="'+d+'"/></svg>').join('');
   });
   await p.screenshot({path:'outline-check.png'});
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
