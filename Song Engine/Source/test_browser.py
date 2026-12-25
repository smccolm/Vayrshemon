"""Exercise this local player in a temporary headless Chrome profile. No web services required."""
from pathlib import Path
import json,os,subprocess,time,tempfile,base64,urllib.request
import websocket

def test(root,output):
    output.mkdir(parents=True,exist_ok=True)
    exe=Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe'
    with tempfile.TemporaryDirectory(dir=output,ignore_cleanup_errors=True) as profile:
        chrome=subprocess.Popen([str(exe),'--headless=new','--no-first-run','--disable-sync','--disable-background-networking',
              '--mute-audio','--disable-extensions','--autoplay-policy=no-user-gesture-required',
              '--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            port=Path(profile)/'DevToolsActivePort'
            for _ in range(160):
                if port.exists() and port.read_text().strip():break
                time.sleep(.1)
            url='http://127.0.0.1:'+port.read_text().splitlines()[0]+'/json/list'
            page=next(p for p in json.load(urllib.request.urlopen(url,timeout=5)) if p['type']=='page')
            ws=websocket.create_connection(page['webSocketDebuggerUrl'],suppress_origin=True,timeout=15)
            seq=0;errors=[]
            def call(method,**args):
                nonlocal seq
                seq+=1
                ws.send(json.dumps(dict(id=seq,method=method,params=args)))
                while True:
                    msg=json.loads(ws.recv())
                    if msg.get('method')=='Runtime.exceptionThrown':errors.append(msg['params']['exceptionDetails'])
                    if msg.get('id')==seq:break
                if 'error' in msg:raise ValueError(msg['error'])
                return msg['result']
            def js(code):
                result=call('Runtime.evaluate',expression=code,returnByValue=True,awaitPromise=True,userGesture=True)
                if 'exceptionDetails'in result:raise ValueError(result['exceptionDetails'])
                return result['result'].get('value')
            def ready(expr):
                for _ in range(120):
                    if js(expr):return
                    if errors:raise ValueError(errors)
                    time.sleep(.08)
                raise TimeoutError((expr,js("document.body.innerText.slice(0,300)"),errors))
            def snap(name):
                time.sleep(.15)
                (output/(name+'.png')).write_bytes(base64.b64decode(call('Page.captureScreenshot',format='png')['data']))
            call('Runtime.enable')
            call('Emulation.setDeviceMetricsOverride',width=1366,height=850,deviceScaleFactor=1,mobile=False)
            call('Page.navigate',url=(root/'Song Engine.html').as_uri())
            ready("document.readyState==='complete' && !!document.getElementById('play')")
            ready("film.readyState>=2 && pending===null")
            js("go(5);void 0")
            ready("!film.seeking && film.readyState>=2")
            snap('film')
            js("$('showLyrics').click();go(song.rows.find(r=>r.key==='18')?.a??song.rows[0].a);void 0")
            ready("!film.seeking && document.querySelectorAll('.live').length>=4")
            assert js("document.fonts.check('25px Thimfora')")
            snap('lyrics')
            if js("!!song.score"):
                js("$('showScore').click()")
                ready("!$('notes').hidden && $('notes').naturalWidth>0 && $('measure').offsetWidth>0")
                snap('score')
                js("$('loopBar').click();$('backing').click()")
                ready("!voice.paused && !film.paused && voice.readyState>=2 && film.currentTime>repeat.start+.2")
                ready("Math.abs(voice.currentTime-film.currentTime)<.11")
                js("buttons[1].click()")
                ready("pending===null && which===1 && !film.paused && !voice.paused && !film.seeking && !voice.seeking && Math.abs(voice.currentTime-film.currentTime)<.11")
                js("$('rehearsal').click()")
                ready("layer==='rehearsal' && !voice.paused && !voice.seeking && Math.abs(voice.currentTime-film.currentTime)<.11")
                js("film.pause();$('study').click()")
                snap('review')
                js("$('pairs').children[4].click()")
                ready("which===0 && comparison && !film.paused && !film.seeking && !voice.paused && layer==='backing'")
                js("seek(comparison.end-.25)")
                ready("which===1 && comparison && !film.paused && !film.seeking && !voice.paused && layer==='backing'")
                js("seek(comparison.end-.25)")
                ready("comparison===null && film.paused && voice.paused")
                js("go(song.rows.find(r=>r.key==='18').a)")
            js("$('files').click()")
            ready("$('coverImage').naturalWidth===1920")
            snap('files')
            js("$('closeDrawer').click();$('showLyrics').click()")
            call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
            ready("document.querySelector('.live') && document.querySelector('.live').getBoundingClientRect().top<$('textRows').getBoundingClientRect().bottom")
            snap('phone')
            assert js("document.body.scrollWidth<=innerWidth && !$('alert').textContent")
            # Use the actual local files and controls, including different takes
            # of one song. Check the clicked word itself in all four columns.
            queue=js("collection.flatMap((item,i)=>item.takes.map((s,j)=>[i,j,s.title]))")
            for i,j,title in queue:
                if j:
                    js(f"buttons[{j}].click()")
                else:
                    js(f"$('songChoice').selectedIndex={i};$('songChoice').dispatchEvent(new Event('change'))")
                ready(f"song===collection[{i}].takes[{j}] && pending===null && !film.seeking && film.readyState>=2")
                assert js("film.videoWidth===1920 && film.videoHeight===1080")
                js("""$('showLyrics').click();
                    window.testWord=song.rows[Math.floor(song.rows.length/2)].words
                        .reduce((a,b)=>a.b-a.a>b.b-b.a?a:b);
                    wordButtons.get(testWord)[1].click()""")
                ready("""!film.paused && !film.seeking && film.currentTime>=testWord.a &&
                      film.currentTime<testWord.b && wordButtons.get(testWord).length===4 &&
                      wordButtons.get(testWord).every(b=>b.classList.contains('live'))""")
                js("film.pause()")
                assert js("!$('alert').textContent"),title
            print(len(queue),'films decoded, sought and highlighted')
            assert not errors,errors
            print('Browser checks passed',root)
            ws.send(json.dumps(dict(id=seq+1,method='Browser.close')))
            ws.close()
            chrome.wait(timeout=5)
        finally:
            if chrome.poll() is None:chrome.terminate();chrome.wait()
if __name__=='__main__':
    import sys
    base=Path(__file__).resolve().parents[1]
    test(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base,base.parent/'.local/song-engine-qa')
