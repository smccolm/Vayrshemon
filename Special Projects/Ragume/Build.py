"""Rebuild Ragume with the project lexicon and audit the lyric text before singing."""
from pathlib import Path
import json
import re
import runpy
import subprocess
import sys
import unicodedata

folder = Path(__file__).resolve().parent
builder = runpy.run_path(str(folder.parent / 'Ten songs' / 'build.py'))
compile_song = builder['song']
compile_song.__globals__['D'] = folder.parent
lang = builder['L']
source = folder / 'Ragume.song'
song = compile_song(source)
keys = [source.read_text(encoding='utf8').splitlines()[0]]
rows = [line for s in song['sections'] for line in s['rows']]
keys += [r['analysis'] for r in rows if not r['analysis'].startswith('~')]
used = {key.split(':')[0] for line in keys for key in re.findall(r'[a-z_:]+',line)}
extras = set('one two three four five six seven eight nine ten eleven twelve first second third fourth fifth sixth seventh eighth ninth tenth half once twice double single pair'.split())
blocked = {key for key,item in lang.lexicon.items() if item.get('pos') in ('numeral','quantifier') or key in extras}
def norm(word):
    return ''.join(c for c in unicodedata.normalize('NFD',word.casefold()) if c.isalpha())
forms = {}
for key in blocked:
    word = lang.lexicon[key].get('roman','')
    if word:
        forms.setdefault(norm(word),[]).append(key)
reading = [song['title'],song['lyrics']] + [r['reading'] for r in rows]
words = {norm(w) for line in reading for w in re.findall(r"[^\W\d_]+",line)}
overlap = {w:forms[w][:5] for w in sorted(words & forms.keys())}
digits = sorted({c for line in reading+[r['native'] for r in rows] for c in line if c.isnumeric()})
audit = dict(lexicalClasses=['numeral','quantifier'], excludedKeys=len(blocked), semanticKeys=sorted(used),
             matchedKeys=sorted(used & blocked), normalizedCandidates=overlap, digits=digits)
checker = Path.home()/'.codex/skills/suno-use/scripts/check_form.py'
result = subprocess.run([sys.executable,'-B',str(checker),str(folder/'Suno lyrics.txt'),'--no-digits',
                         '--title',song['title'],'--hook','Ra-gu-meh','--ban','neksus'],
                        capture_output=True,encoding='utf8',check=True)
report = json.loads(result.stdout)
report['review'] = audit
builder['put'](folder/'Form check.json',json.dumps(report,ensure_ascii=False,indent=2))
print({k:v for k,v in report.items() if k!='sections'})
assert not (digits or audit['matchedKeys'] or report['errors'] or 'neksus' in words)
assert len(song['lyrics'])<=5000 and len(song['style'])<=1000
