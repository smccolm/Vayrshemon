"""Make listening pairs with a one-second space. Preserve within-take levels."""
from measurements import *
if __name__=='__main__':
    pal=home.parents[1]/'Palila fawe/Listening study/Media'
    m=sig('mix')
    layers={'I':measure.pcm(pal/'0mix.mp3',44100),'II':measure.pcm(pal/'1mix.mp3',44100),'Wake':m,'Voices':sig('v'),'Backing':sig('b')}
    examples={'Hands and voices':[('II',46,52.2),('II',55.6,61.45),('Wake',158.7,172.98)],
              'The last word':[('I',324.95,332.74),('Wake',256.7,276.84)],
              'Late vibrato':[('I',187.4,192.1),('Wake',245.58,251.42),('Voices',245.58,251.42)],
              'What crosses':[('Wake',120.36,128.57),('Voices',120.36,128.57),('Backing',120.36,128.57)],
              'Three entrances':[('Wake',11.4,20.5),('Wake',59.72,68.9),('Wake',219.72,229)]}
    manifest=[]
    for name,ex in examples.items():
        parts=[];t=0
        for key,a,b in ex:
            seg=cut(layers[key],a,b).copy()
            assert len(seg)==round((b-a)*44100)
            shape=np.linspace(0,1,600)[:,None]
            seg[:600]*=shape;seg[-600:]*=shape[::-1]
            parts.append(seg)
            manifest.append(dict(file=name+'.mp3',offset=round(t,2),source=key,start=a,stop=b))
            parts.append(np.zeros((44100,2),'f'));t+=b-a+1
        result=np.concatenate(parts[:-1])
        sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar','44100','-i','-','-b:a','256k',str(home/(name+'.mp3'))],input=result.astype('<f4').tobytes(),check=True)
        assert abs(len(measure.pcm(home/(name+'.mp3'),44100))-len(result))<100
    tsv('Listening pairs.tsv',manifest)
    tests=[]
    for key,raw in [('Palila I mix',layers['I']),('Palila I voices',measure.pcm(pal/'0v.mp3',44100)),('Wake mix',m),('Wake voices',layers['Voices'])]:
        windows=[(188.23,189.48,71),(190.30,191.55,71)] if key.startswith('Palila') else [(246.91,248.60,77),(248.70,250.52,77)]
        for a,b,n in windows:
            tests.append(dict(layer=key,a=a,b=b,note=chroma_notation(n),**peaktrack(raw,a,b,n)[0]))
    tsv('Vibrato comparison.tsv',tests)
