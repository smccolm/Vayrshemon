"""Preview only the single songbook on this computer for up to twenty minutes."""
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from time import monotonic
book=Path(__file__).with_name('Beyond Ragume.html')
class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!=host:
            return self.send_error(404)
        raw=book.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
with HTTPServer(('127.0.0.1',0),Preview) as server:
    host='127.0.0.1:'+str(server.server_port)
    print('http://'+host+'/',flush=True)
    server.timeout=1
    end=monotonic()+1200
    while monotonic()<end and not book.with_suffix('.stop').exists():
        server.handle_request()
