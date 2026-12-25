"""Make a short, silent triptych from the installed films. No speed change."""
from analyse import *
from subprocess import run

def preview():
    args=[]
    cuts=[]
    for end in [False,True]:
        for j,n in enumerate(seasons):
            s=read(folder(n)/'performance.json')
            start=s['outro'] if end else .5
            num=140 if end else 180
            args+=['-ss',str(round(start*30)/30),'-t',str(num/30),'-i',str(E/audio(n).with_suffix('.mp4').name)]
            i=j+3*end
            cuts.append(f'[{i}:v]crop=1920:636:0:444,scale=1152:382:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[v{i}]')
    cuts+=['[v0][v1][v2]vstack=inputs=3:shortest=1[a]',
           '[v3][v4][v5]vstack=inputs=3:shortest=1[b]',
           '[a][b]concat=n=2:v=1:a=0[out]']
    run(['ffmpeg','-v','error','-y',*args,'-filter_complex',';'.join(cuts),'-map','[out]','-an',
         '-r','30','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'Title flights.mp4')],check=True)

def compare(temporal=False):
    """Stack a matching moment of the painting over its Cycles successor."""
    args=[]
    cuts=[]
    for i,n in enumerate(seasons):
        file=audio(n).with_suffix('.mp4').name
        for root in (cache/('before-flight' if temporal else 'before-cycles'),E):
            args+=['-ss','1.6' if temporal else '1','-t','5' if temporal else '4','-i',str(root/file)]
        for j in (2*i,2*i+1):
            width=1130 if temporal else 1920
            cuts.append(f'[{j}:v]crop={width}:636:0:444,setsar=1,setpts=PTS-STARTPTS[v{j}]')
        cuts.append(f'[v{i*2}][v{i*2+1}]vstack=inputs=2:shortest=1[p{i}]')
    cuts.append('[p0][p1][p2]concat=n=3:v=1:a=0[out]')
    run(['ffmpeg','-v','error','-y',*args,'-filter_complex',';'.join(cuts),'-map','[out]','-an',
         '-r','30','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
         str(D/('Flight comparison.mp4' if temporal else 'From painting to Cycles.mp4'))],check=True)

if __name__=='__main__':
    preview()
    if '--compare' in sys.argv:compare()
    if '--flight' in sys.argv:compare(True)
