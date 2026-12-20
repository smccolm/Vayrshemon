"""Prepare the ten independent scores. Run from this folder or the project root."""
from pathlib import Path
import re, json, sys, runpy, unicodedata, subprocess
out = Path(__file__).resolve().parent
g = runpy.run_path(str(out.parent/'Ten songs/build.py'))
write = g['put']
compose = g['song']
compose.__globals__['D'] = out
L = g['L']
extra = 'one two three four five six seven eight nine ten eleven twelve first second third fourth fifth sixth seventh eighth ninth tenth half once twice double single pair'.split()
excluded = {k for k,v in L.lexicon.items() if v.get('pos') in ('numeral','quantifier') or k in extra}
def norm(w):
    return ''.join(c for c in unicodedata.normalize('NFD',w.casefold()) if c.isalpha())
avoid = {norm(L.lexicon[k].get('roman','')):k for k in excluded}
def triples(s):
    w=[norm(m) for m in re.findall(r'[^\W\d_]+',s)]
    return [(i,' '.join(w[i:i+n])) for i in range(len(w)) for n in range(1,1+(len(w)-i)//3)
            if w[i:i+n]==w[i+n:i+n*2]==w[i+n*2:i+n*3]]
assert triples('aa BB, aa bb.\n(Aa bb)') and not triples('hello hello, good morning')
def fnv(txt):
    h=2166136261
    for ch in txt:
        h=((h^ord(ch))*16777619)&0xffffffff
    return h
checker = Path.home()/'.codex/skills/suno-use/scripts/check_form.py'
audit = []
scores = []
for filename in ('Crossing','Landfall','Return'):
    chunks = re.split(r'^# (\d+) *$', (out/(filename+'.txt')).read_text(encoding='utf8'),flags=re.M)
    for num,content in zip(chunks[1::2],chunks[2::2]):
        lines=content.strip().splitlines()
        lines.insert(3,'Beyond Ragume · original Vayrshemon')
        source=out/(num+'.song')
        write(source,'\n'.join(lines))
        s=compose(source)
        rows=[r for sec in s['sections'] for r in sec['rows']]
        src=[lines[0]]+[r['analysis'] for r in rows if not r['analysis'].startswith('~')]
        keys={k.split(':')[0] for line in src for k in re.findall('[a-z_:]+',line)}
        lyrics=s['lyrics']
        alltext='\n'.join([s['title'],lyrics]+[r['reading'] for r in rows]+[r['native'] for r in rows])
        words={norm(w) for w in re.findall(r'[^\W\d_]+',alltext)}
        check=subprocess.run([sys.executable,'-B',str(checker),str(out/num/'Suno lyrics.txt'),'--no-digits','--title',s['title'],'--ban','neksus','--ban','ra-gu-meh'],capture_output=True,encoding='utf8')
        a=json.loads(check.stdout)
        a['triples']={field:triples('\n'.join(r[field] for r in rows)) for field in ('reading','sung')}
        a['numberKeys']=sorted(excluded&keys)
        a['lookalikes']={w:avoid[w] for w in words&avoid.keys() if w}
        a['digits']=sorted({c for c in alltext if c.isnumeric()})
        a['sourceKeys']=sorted(keys)
        a['excludedKeys']=len(excluded)
        a['fields']={k:fnv(s[k]) for k in ('title','style','lyrics')}
        write(out/num/'Review.json',json.dumps(a,ensure_ascii=False,indent=2))
        audit.append({k:v for k,v in a.items() if k not in ('sections','sourceKeys')})
        print('lines',len(rows),'replies',a['replies'],'candidates',a['lookalikes'],'triples',a['triples'])
        assert not (a['errors'] or a['digits'] or a['numberKeys'] or any(a['triples'].values()))
        assert len(lyrics)<5000 and 0<len(s['style'])<=1000 and not re.search(r'(?i)\b(?:neksus|ragume)\b',lyrics)
        s['fields']=a['fields']
        scores.append(s)
for k in ('title','lyrics','style'):
    assert len({s[k] for s in scores})==len(scores)==10
print('sung lines and replies',sum(x['sung_lines'] for x in audit),sum(x['replies'] for x in audit))
write(out/'Scores.json',json.dumps(scores,ensure_ascii=False,indent=1))
write(out/'Audit.json',json.dumps(audit,ensure_ascii=False,indent=1))
