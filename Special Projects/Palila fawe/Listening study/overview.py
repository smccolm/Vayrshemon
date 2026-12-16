"""Render the two original recordings against the same clock and frequency scale."""
from pathlib import Path
import os, json, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
os.chdir(Path(__file__).resolve().parent)
media=Path('Media')
songs=json.loads((media/'evidence.js').read_text(encoding='utf-8').split('=',1)[1].strip()[:-1])['songs']
q=2
bg='#0b1b23';fg='#fff3d9';muted='#b1c9ce';gold='#f0bf78';aqua='#78dbce'
paper=Image.new('RGB',(1500*q,1050*q),bg)
d=ImageDraw.Draw(paper)
def label(x,y,s,size=18,col=fg,font='segoeui',anchor='lm'):
    f=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',round(size*q))
    d.text((x*q,y*q),s,font=f,fill=col,anchor=anchor)
def line(x,y,x1,y1,col='#35525b',width=1):
    d.line((x*q,y*q,x1*q,y1*q),fill=col,width=round(width*q))
def tm(t):
    return f'{int(t//60)}:{int(t%60):02d}'
label(53,39,'V A Y R S H E M O N      /      L I S T E N I N G   S T U D Y     0 2',15,aqua,'segoeuib')
label(1446,39,'SUNO   v6-mini     /     TWO FULL MIXES     /     10:06.28',16,muted,'segoeuib','rm')
label(52,96,'Palila fāwe',53,fg,'georgia')
label(342,102,'One refrain, two crews',32,muted,'georgiai')
label(54,151,'Both crews reach the first chorus at about 135 BPM. Listen to how much longer the voices in I linger between the last two choruses.',21,fg)
marks=[
 [(11.15,'Aa … ai'),(46.85,'Net'),(83.1,'Palila  1'),(121.45,'Chart'),(153.63,'Palila  2'),(188.45,'merjongun'),(208.56,'Tē lym'),(244.44,'Palila  3'),(261.45,'D5'),(297.4,'Hand'),(318,'Count')],
 [(12.45,'Aa … ai'),(35.6,'Net'),(60.02,'omi'),(71.48,'Palila  1'),(99.38,'Chart'),(131.69,'Palila  2'),(152.45,'Islands'),(183.38,'za’jel'),(201.91,'Palila  3'),(229,'E♭5'),(253,'Hand'),(266,'Count')]]
x0=111;ex=1446
xp=lambda t:x0+t/songs[0]['length']*(ex-x0)
for i,s in enumerate(songs):
    y=187+380*i;L=s['length'];x1=round(xp(L))
    color=[gold,aqua][i]
    line(54,y,ex,y)
    label(54,y+36,['I','II'][i],29,color,'georgia')
    label(x0,y+36,['The voyage','The dance'][i],31,fg,'georgia')
    label(ex,y+36,['5:32.80     /     −12.8 LUFS     /     7.6 LU range','4:33.48     /     −12.9 LUFS     /     8.2 LU range'][i],20,muted,anchor='rm')
    wave=np.frombuffer(base64.b64decode(s['waves'][0]),dtype='u1')
    ww=(x1-x0)*q
    v=np.maximum.reduceat(wave,np.arange(ww)*len(wave)//ww)
    y0=y+134
    for j,a in enumerate(v):
        t=round(37*q*float(a)/255)
        d.line((x0*q+j,y0*q-t,x0*q+j,y0*q+t),fill=color,width=1)
    graph=y+177;gh=143
    with Image.open(media/f'{i}mix.png') as im:
        paper.paste(im.convert('RGB').resize((ww,gh*q),Image.Resampling.LANCZOS),(x0*q,graph*q))
    for hz,txt in [(10000,'10 kHz'),(1000,'1 kHz'),(100,'100 Hz')]:
        yy=graph+gh*np.log(16000/hz)/np.log(16000/45)
        label(x0-15,yy,txt,15,muted,anchor='rm')
    for t in list(range(0,int(L-15),30))+[round(L)]:
        x=min(x1,xp(t));line(x,graph+gh,x,graph+gh+7,muted);label(x,graph+gh+22,tm(t),16,muted,anchor='mm')
    for t,desc in marks[i]:
        x=xp(t)
        align='mm'
        if t==188.45:x-=11
        if t in (60.02,244.44):align='rm'
        if t in (71.48,261.45):align='lm'
        label(x,y+77,desc,17,color if desc.startswith('Palila') else fg,'segoeuib' if desc.startswith('Palila') else ('seguisym' if '♭' in desc else 'segoeui'),align)
        x=xp(t)
        for v0 in range(y+92,graph+gh-3,9):line(x,v0,x,v0+4,'#fffbea',1)
    if i:
        j=x1+33
        line(j,y+123,ex,y+123)
        label(j,y+162,'59.32 s',35,gold,'georgia')
        for n,txt in enumerate(['extra in Take I.','The first verse waits','eleven seconds longer.','From the second title','to the third, I takes','twenty seconds more.']):
            label(j,y+196+n*24,txt,17,muted)
line(54,947,ex,947)
label(54,978,'Each waveform shows 10 ms peaks. Below it, warmer colors show stronger frequencies on a logarithmic scale from 45 Hz to 16 kHz.',18,muted)
label(54,1011,'The clock and color scale are the same in both rows. Vertical marks locate phrases by ear. Loudness and range follow EBU R128.',18,muted)
paper.save('Two takes.png',optimize=True)
if (Path('../../../.local/palila-audio')).exists():
    paper.resize((1350,945),Image.Resampling.LANCZOS).save('../../../.local/palila-audio/proof.png')
