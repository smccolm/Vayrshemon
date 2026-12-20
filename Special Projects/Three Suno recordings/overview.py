"""Render a compact full-mix comparison from the measurements and spectrogram matrices."""
from measure import *
from PIL import ImageDraw,ImageFont
import base64
directory=Path('Media')
songs=json.loads((directory/'audio.js').read_text(encoding='utf-8').split(' = ',1)[1].strip()[:-1])
q=2
w=1500
h=1340
bg='#10141b';fg='#fbf1df'; muted='#bcc4d1';accent='#ffce88';green='#87ddd8'
paper=Image.new('RGB',(w*q,h*q),bg)
draw=ImageDraw.Draw(paper)
def label(x,y,s,size=19,c=fg,font='segoeui',anchor='lm'):
    f=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',round(size*q))
    draw.text((x*q,y*q),s,font=f,fill=c,anchor=anchor)
def line(a,b,c,d,col,width=1):
    draw.line((a*q,b*q,c*q,d*q),fill=col,width=round(width*q))
def tm(t):
    return f'{int(t//60)}:{int(t%60):02d}'
label(58,42,'N A R A P H I M    /    L I S T E N I N G   N O T E S',16,accent,'segoeuib')
label(1441,42,'ORIGINAL STEREO MIXES     /     18:18 TOTAL',16,muted,'segoeuib','rm')
label(55,100,'Voice, choir and the return of the beat',47,fg,'georgia')
label(58,152,'Each row spans the full song. The gold waveform shows peak level. Brighter colors below it show stronger frequencies.',21,muted)
titles=['I am Meant to Rise!','It’s Good to Be Bad II','Free In The Fire']
marks=[
 [(26.3,'Loudest 3 s'),(73,'First refrain'),(149,'Second refrain'),(194,'Verse 4'),(226,'Final refrain'),(300,'Brass')],
 [(32,'“Late”'),(87,'Sung direction'),(106,'Title'),(210,'Title'),(259,'Solo'),(333,'“Black”'),(361,'Title'),(427,'“Bad”')],
 [(26,'Drums'),(77.5,'First drop'),(164.1,'Second drop'),(236.5,'Belt'),(250.7,'Final drop'),(294,'Voices alone')]
]
for i,song in enumerate(songs):
    y=188+350*i;xx=105;ex=1440;ww=ex-xx
    L=song['length']
    xp=lambda sec:xx+sec/L*ww
    line(57,y,ex,y,'#343943')
    label(58,y+36,'0'+str(i+1),19,accent,'segoeuib')
    label(xx,y+35,titles[i],32,fg,'georgia')
    label(ex,y+35,tm(round(L))+'      /      ≈ '+str(song['bpm'])+' BPM      /      '+str(song['integrated']).replace('-','−')+' LUFS      /      '+str(song['lra'])+' LU range',19,muted,'segoeui','rm')
    wave=np.frombuffer(base64.b64decode(song['waves'][0]),dtype='u1')
    y0=y+125
    v=np.maximum.reduceat(wave,np.arange(ww*q)*len(wave)//(ww*q))
    for j,a in enumerate(v):
        t=round(34*q*float(a)/255)
        draw.line((xx*q+j,y0*q-t,xx*q+j,y0*q+t),fill='#e4ad72',width=1)
    graph=y+164;gh=132
    with Image.open(directory/f'{i}mix.png') as im:
        paper.paste(im.convert('RGB').resize((ww*q,gh*q),Image.Resampling.LANCZOS),(xx*q,graph*q))
    for hz,txt in [(10000,'10 kHz'),(1000,'1 kHz'),(100,'100 Hz')]:
        yy=graph+gh*np.log(16000/hz)/np.log(16000/45)
        label(xx-13,yy,txt,15,muted,anchor='rm')
    for t in list(range(0,int(L-15),30))+[round(L)]:
        x=min(ex,xp(t));line(x,graph+gh,x,graph+gh+7,'#8490a3');label(x,graph+gh+21,tm(t),16,muted,anchor='mm')
    for t,desc in marks[i]:
        x=xp(t)
        align='mm'
        if i==1 and t in (87,333) or i==2 and t==236.5:align='rm'
        if i==1 and t in (106,361) or i==2 and t==250.7:align='lm'
        label(x,y+72,desc,17,green,'segoeuib',align)
        for v0 in range(y+88,graph+gh-3,9):line(x,v0,x,v0+4,'#eafbf7',1.1)
line(57,1238,1440,1238,'#343943')
label(57,1272,'Time runs left to right. The frequency scale is logarithmic, from 45 Hz to 16 kHz. Vertical markers identify selected passages.',18,muted)
label(57,1303,'Loudness and range use EBU R128. Tempo is estimated from repeated attacks. See the listening guide for the prompt comparisons.',18,muted)
paper.save('Three recordings.png',optimize=True)
paper.resize((1350,1206),Image.Resampling.LANCZOS).save(cache/'proof.png')
