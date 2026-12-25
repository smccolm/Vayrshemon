"""Short-lived, loopback only playback check. Serves the named films and their offline player assets."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote,urlsplit
import re,time,sys
from session import paths,D,movie_name
files={'/'+movie_name(n):D.parent/movie_name(n) for n in paths}
assert all(p.is_file() for p in files.values())
for p in [D/'Play Seven.html',D/'tracks.js',*D.glob('Performances/*/card.png'),*D.glob('Performances/*/lyrics.*')]:
    files['/Seven/'+p.relative_to(D).as_posix()]=p
if '--catalog' in sys.argv:
    for pattern in ['*.mp4','Source/controls.js','Source/player.css','Performances/*.js',
                    'Performances/*.ttf','Performances/*.png','Performances/*.mp3','My Sky/*.png',
                    'Mountains/Performances/*/card.png','Mountains/Performances/*/lyrics.*']:
        for asset in D.parent.glob(pattern):
            files['/'+asset.relative_to(D.parent).as_posix()]=asset

class Stream(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        p=unquote(urlsplit(self.path).path)
        if self.headers.get('Host')!=host:return self.send_error(404)
        if p=='/test' and '--catalog' in sys.argv:
            html=(D.parent/'Song Engine.html').read_text('utf8').replace('</body>',"""<script>
            document.addEventListener('DOMContentLoaded',()=>{
              const report=document.createElement('p');document.body.prepend(report);
              const queue=collection.flatMap((item,i)=>item.takes.map((take,j)=>[i,j,take]));
              const total=queue.length;
              film.volume=0;
              let target=null;
              film.addEventListener('timeupdate',()=>{
                if(!queue.length||film.seeking||film.paused||film.readyState<2||pending!==null)return;
                const [index,take,expected]=queue[0];
                if(song!==expected||film.videoWidth!==1920||film.videoHeight!==1080)return;
                if(!target&&film.currentTime>.1){
                  $('showLyrics').click();
                  const mid=Math.floor(song.rows.length/2);
                  const words=song.rows.slice(mid-2,mid+3).flatMap(row=>row.words);
                  target=words.reduce((a,b)=>a.b-a.a>b.b-b.a?a:b);
                  wordButtons.get(target)[1].click();
                }else if(target&&film.currentTime>=target.a&&film.currentTime<target.b&&
                         wordButtons.get(target).every(b=>b.classList.contains('live'))){
                  report.textContent+=song.title+' • ';
                  queue.shift();target=null;
                  if(!queue.length){
                    film.pause();report.textContent+='All '+total+' decoded, sought and highlighted.';return;
                  }
                  const [i,j]=queue[0];
                  if(i!==index){$('songChoice').selectedIndex=i;$('songChoice').onchange()}
                  else buttons[j].click();
                }
              });
              start();
            });
            </script></body>""")
        elif p=='/Seven/test':
            html=(D/'Play Seven.html').read_text('utf8').replace('</body>',"""<script>
            const report=document.createElement('p');document.body.prepend(report);report.style.padding='12px';
            let played=0,seen=0;
            v.muted=true;
            v.addEventListener('timeupdate',()=>{
              if(index!==played||v.readyState<2||v.paused)return;
              if(seen===0&&v.currentTime>.24){
                seen=1;
                const items=get('cue').children;items[Math.floor(items.length/2)].click();
              }else if(seen===1&&v.currentTime>20&&v.currentTime<v.duration-3&&!v.seeking){
                seen=2;
                report.textContent+=tracks[index].title+' '+v.videoWidth+'×'+v.videoHeight+' at '+clock(v.currentTime)+' • ';
                v.currentTime=v.duration-.61;
              }else if(seen===2&&!v.seeking&&v.currentTime>v.duration-.58){
                played++;seen=0;
                if(played===tracks.length)report.textContent+='All seven decoded and sought.';
              }
            });
            play();
            </script></body>""")
        else:html=None
        if html is not None:
            b=html.encode('utf8')
            self.send_response(200);self.send_header('Content-Type','text/html;charset=utf-8')
            self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
        if p not in files:return self.send_error(404)
        src=files[p];size=src.stat().st_size
        mime={'.css':'text/css','.ttf':'font/ttf','.mp3':'audio/mpeg','.js':'application/javascript','.html':'text/html','.mp4':'video/mp4','.png':'image/png'}.get(src.suffix,'text/plain')
        start,end=0,size-1
        rg=re.fullmatch('bytes=([0-9]+)-([0-9]*)',self.headers.get('Range',''))
        if rg:
            start=int(rg.group(1));end=min(end,int(rg.group(2) or end))
            if start>end:return self.send_error(416)
        self.send_response(206 if rg else 200)
        if rg:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Content-Type',mime)
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(end-start+1))
        self.end_headers()
        with src.open('rb') as f:
            f.seek(start)
            try:
                while f.tell()<=end:
                    chunk=f.read(min(end+1-f.tell(),262144))
                    if not chunk:break
                    self.wfile.write(chunk)
            except (ConnectionError,OSError):pass
with ThreadingHTTPServer(('127.0.0.1',0),Stream) as srv:
    host='127.0.0.1:'+str(srv.server_port)
    print('http://'+host+('/test' if '--catalog' in sys.argv else '/Seven/test'),flush=True)
    srv.timeout=1;stop=time.monotonic()+240
    while time.monotonic()<stop and not (D/'end-test.flag').exists():srv.handle_request()
