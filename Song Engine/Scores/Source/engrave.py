"""One set of bar splits and ties shared by the engraved and interchange scores."""
from ensemble import *
import subprocess,shutil
lily=cache/'deps'/'lilypond-binaries'/'bin'/'lilypond.exe'
clefs=['treble','treble','treble','treble_8','treble','bass_8','percussion']
drums={36:'bd',38:'sn',42:'hh',46:'hho',45:'tomml',49:'cymc'}
durations={16:'1',12:'2.',8:'2',6:'4.',4:'4',3:'8.',2:'8',1:'16'}
def tempos(i):
    return [{0:136,14:134,42:135,67:136,92:137,121:138,176:135,180:132,185:105,186:115,187:136},
            {0:124,1:134,15:135,62:136,77:137,106:136,115:137,133:138,154:126}][i]
def fragments(part,bars):
    idx=0
    for lo,hi in zip(bars,bars[1:]):
        t=lo;segments=[]
        while t<hi:
            while idx<len(part) and part[idx]['end']<=t:idx+=1
            n=part[idx] if idx<len(part) else None
            if not n or n['t']>t:
                end=min(hi,n['t']) if n else hi
                n=None
            else:end=min(hi,n['end'])
            full=not n and t==lo and end==hi
            while t<end:
                step=t-lo
                for size in durations:
                    if size>end-t:continue
                    if size in (12,16) and step not in (0,4):continue
                    if size==8 and step%4:continue
                    if size==6 and (step%2 or step%8>2):continue
                    if size==4 and step%4 and (not n or step%2 or step%8>4):continue
                    if size==3 and (step%4 not in (0,1) or not n):continue
                    if size==2 and step%2 and (not n or step%4>1):continue
                    break
                segments.append((t,size,n,bool(n and n['t']<t),bool(n and n['end']>t+size),full))
                t+=size
        yield segments
def lily_pitch(p):
    oct=p//12-4
    return 'c des d ees e f fis g aes a bes b'.split()[p%12]+"'"*oct+","*(-oct)
def bartext(d,k,lines):
    i=d['take'];bars=d['bars']
    mode=r'\drummode' if k==6 else r'\absolute'
    staff=r'\new DrumStaff' if k==6 else r'\new Staff'
    st=[staff+' '+r'\with { instrumentName = "'+names[k]+r'" shortInstrumentName = "'+short[k]+'" } '+mode+' {']
    st+=[r'\clef "'+clefs[k]+'"']
    if k!=6:st.append([r'\key c \major',r'\key bes \major'][i])
    content=[]
    for j,bar in enumerate(lines):
        tokens=[]
        if j==0 or (j==1 and i==0):tokens+=[r'\time '+str((bars[j+1]-bars[j])//4)+'/4']
        if k==0:
            if str(j) in d['sections']:tokens+=[r'\mark \markup \box \pad-markup #0.45 \small \bold "'+d['sections'][str(j)]+'"']
            if j in tempos(i):tokens+=[r'\tempo 4 = '+str(tempos(i)[j])]
        for t,x,n,stop,start,full in bar:
            if n:
                ps=[drums[p] if k==6 else lily_pitch(p) for p in n['p']]
                z=ps[0] if len(ps)==1 else '<'+' '.join(ps)+'>'
            else:z='R' if full else 'r'
            z+=durations[x]
            if start:z+='~'
            if n and not stop and 'dyn' in n:z+='\\'+n['dyn']
            tokens.append(z)
        content.append('  '+' '.join(tokens)+' |')
    return '\n'.join(st+content+[r'\bar "|."','}'])
def sung(lines):
    res=[r'\new Lyrics \lyricmode {']
    for bar in lines:
        seg=[]
        for t,x,n,stop,start,full in bar:
            if n and not stop and 'lyric' in n:
                seg.append('"'+n['lyric']+'"'+durations[x]+(' --' if n['syl'] in ('begin','middle') else ''))
            else:seg.append(r'\skip '+durations[x])
        res.append('  '+' '.join(seg))
    return '\n'.join(res+['}'])
def chart(d):
    lookup={t:(p,q)for t,p,q in d['chords']}
    res=[r'\new ChordNames \chordmode { \set chordChanges = ##t']
    for a in range(0,d['bars'][-1],8):
        if a in lookup:
            p,q=lookup[a]
            ch=lily_pitch(p+48)+'2'+{'major':'','minor':':m','power':':5'}[q]
        res.append(ch)
    return ' '.join(res+['}'])
def render(i,vocal=False):
    d=data(i)
    ly=r'''\version "2.25.12"
#(set-global-staff-size 15.6)
\paper {
  #(set-paper-size "a3")
  top-margin = 14\mm
  bottom-margin = 14\mm
  left-margin = 16\mm
  right-margin = 16\mm
  indent = 19\mm
  short-indent = 12\mm
  ragged-last-bottom = ##f
  systems-per-page = 2
  system-system-spacing.basic-distance = #24
  system-system-spacing.stretchability = #9
  score-system-spacing.basic-distance = #24
  markup-system-spacing.padding = #3
  print-page-number = ##t
  print-first-page-number = ##t
  oddHeaderMarkup = \markup \unless \on-first-page \fill-line {
     \small \bold "PALILA  FĀWE     /     TAKE @TAKE@" \small \italic "Full score" }
  evenHeaderMarkup = \oddHeaderMarkup
  oddFooterMarkup = \markup \fill-line {
     \small "SONG ENGINE     /     PALILA  FĀWE     @TAKE@"
     \small \bold \fromproperty #'page:page-number-string }
  evenFooterMarkup = \oddFooterMarkup
}
\header {
  title = \markup \fontsize #2.5 "Palila fāwe"
  subtitle = "TAKE  @TAKE@     ·     ENSEMBLE SCORE"
  subsubtitle = "Vayrshemon   /   @DURATION@   /   @BARS@ bars"
  composer = "Naraphim  ·  Suno"
  poet = "Transcribed from the recording"
  tagline = ##f
}
\score {
<<
'''.replace('@TAKE@',takes[i]).replace('@DURATION@',sec(d['grid'][-1])).replace('@BARS@',str(len(d['bars'])-1))
    ly+=chart(d)+'\n'
    for k,part in enumerate(d['parts']):
        if k==2 and vocal:break
        if k in (0,2):ly+=r'\new StaffGroup <<'+'\n'
        lines=list(fragments(part,d['bars']))
        ly+=bartext(d,k,lines)+'\n'
        if k<2:ly+=sung(lines)+'\n'
        if k in (1,6):ly+='>>\n'
    ly+=r'''>>
\layout {
  \context { \Score
    \override BarNumber.break-visibility = ##(#f #f #t)
    \override SpacingSpanner.base-shortest-duration = #(ly:make-moment 1/16)
    \override RehearsalMark.self-alignment-X = #LEFT
    \override RehearsalMark.padding = #1.5
    \override MetronomeMark.padding = #1.5
  }
  \context { \StaffGroup
    \override StaffGrouper.staff-staff-spacing.basic-distance = #13
    \override StaffGrouper.staff-staff-spacing.stretchability = #14
  }
  \context { \Lyrics
    \override LyricText.font-size = #0
    \override LyricHyphen.minimum-distance = #0.5
  }
}
}
'''
    if vocal:
        ly=ly.replace('"a3"','"letter"').replace('15.6)','16.6)').replace('systems-per-page = 2','').replace('ENSEMBLE SCORE','VOCAL SCORE').replace('Full score','Vocal score').replace('= 16\\mm','= 13\\mm').replace('= #24','= #14')
    f=here/f"take-{i+1}{'-voices' if vocal else ''}.ly";f.write_text(ly,encoding='utf8')
    return f
def run(i):
    vocal=i>=2
    f=render(i%2,vocal)
    env=os.environ.copy()
    env['PATH']=str(lily.parent)+';'+str(lily.parent.parent/'libexec')+';'+env['PATH']
    cmd=[str(lily),'--ps','-dno-point-and-click','-o',f'proof{i}',str(f)]
    with (cache/f'lily{i}.log').open('wb')as file:
        r=subprocess.run(cmd,stdout=file,stderr=file,cwd=cache,env=env)
        if not r.returncode and os.getenv('PS_ONLY'):return
        if not r.returncode:
            r=subprocess.run([str(lily.parent.parent/'libexec'/'gs.exe'),'-q','-dBATCH','-dSAFER','-dNOPAUSE','-dAutoRotatePages=/None','-sPAPERSIZE=letter' if vocal else '-sPAPERSIZE=a3','-dFIXEDMEDIA','-sDEVICE=pdfwrite','-dEmbedAllFonts=true','-dSubsetFonts=true',f'-sOutputFile=proof{i}.pdf',f'proof{i}.ps'],stdout=file,stderr=file,cwd=cache,env=env)
    if r.returncode:
        print((cache/f'lily{i}.log').read_text(encoding='utf8',errors='replace')[:2000])
        raise RuntimeError(r)
    shutil.copyfile(cache/f'proof{i}.pdf',out/(name(i%2)+(' - Voices' if vocal else '')+'.pdf'))
if __name__=='__main__':
    for i in [int(a)for a in sys.argv[1:]] or range(4):run(i)
