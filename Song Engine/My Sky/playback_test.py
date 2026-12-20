"""Time-limited loopback preview for checking actual H.264 playback with range support."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlsplit
import time,re
base=Path(__file__).resolve().parent
files={'/play/index.html':(base/'Play My Sky.html','text/html; charset=utf-8'),
       '/play/Rô’nabūor - Video Card.png':(base/'Rô’nabūor - Video Card.png','image/png'),
       '/play/Timed lyrics.tsv':(base/'Timed lyrics.tsv','text/tab-separated-values'),
       '/Naraphim - Rô’nabūor.mp4':(base.parent/'Naraphim - Rô’nabūor.mp4','video/mp4')}
class Stream(BaseHTTPRequestHandler):
    def do_GET(self):
        p=unquote(urlsplit(self.path).path)
        if self.headers.get('Host')!=host or p not in files:return self.send_error(404)
        src,mime=files[p];size=src.stat().st_size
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
    print('http://'+host+'/play/index.html',flush=True)
    srv.timeout=1;stop=time.monotonic()+240
    while time.monotonic()<stop and not (base/'end-test.flag').exists():srv.handle_request()
