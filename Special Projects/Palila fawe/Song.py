"""From authored Vayrshemon semantic keys to native script, reading and performance sheets.
Run from the Vayrshemon workspace root. No changes to the language or editions.
"""
from pathlib import Path
import sys, json, re, html, base64
out = Path(__file__).resolve().parent
root = out.parents[1]
sys.path.insert(0,str(root))
from tools.dictionary_lexicon import language_set
from tools.astronomical_register import load_into
from tools.vayrshemon_idioms import manuscript
lang,historical = language_set()
lang.lexicon = {**historical.lexicon, **lang.lexicon}
load_into(lang)
idioms = {int(e['id'].split('-')[1]):e for g in manuscript() for e in g['entries']}
def write(name,content):
    (out/name).write_text(content.rstrip()+'\n',encoding='utf-8')
style = """132 BPM, D Dorian, sea voyage, ecstatic orchestral dance in 4/4 with a 3+3+2 wood accent. Begin with two dry knocks on a hollow hull, a low female alto call, a younger clear soprano entering before the alto falls silent. A rising four-note open-vowel melody passes from voice to reed pipe to ringing brass. Plucked gut harp, low bowed strings, rolling frame drums, deep dance kick. Short answering mixed crew choir. Intimate narrative verses, long ringing vowels, late vibrato. Complete silence under the lone pickup, then the full beat and choir hit together on Pa-li-la. At the bridge a new choir answers across open water. Last chorus in overlapping counterpoint, soprano soaring above the alto. Cut to two unaccompanied voices and two wooden knocks. Vayrshemon diction, clear syllables, linked apostrophes, pronounce final vowels."""
refrain = """sister give:imp. | Give her a sister!
(ah, sister.) | (Ah, sister.)
sister give:imp. | Give her a sister!
(ah, sister.) | (Ah, sister.)
here one_num, there one_num. | One here, one there.
in each eye, one_num star. | In each eye, a star.
star which descend:pr | Give the setting star
sister give:imp. | a sister!"""
song = """[Intro | two wood knocks, alto and soprano]
~Aa… ai… a-a-ai… | ◇
mother, ah mother. | Mother, ah mother.
(daughter, ah daughter.) | (Daughter, ah daughter.)

[Verse 1 | close solo, plucked harp]
where net shadow cast:pr | Where the net casts shade,
my/hand in her/hand. | my hand in hers.
on my/mother:g thumb_digit | On my mother’s thumb,
fish:g silver. | the silver of a fish.

[Call and response | hands tapping]
thumb_digit borrow:imp, | Borrow the thumb,
(net:g eye return:imp.) | (Give back the mesh.)
here one_num. | One here.
(there one_num.) | (One there.)
between two knot:pl, | Between two knots,
(eye.) | (An eye.)

[Build | two voices overlap]
net:g eye. | The eye of the net.
(sky:g eye.) | (The eye of the sky.)
~Aa… ai… a-a-ai… | ◇
star which descend:pr | Give the setting star

[Chorus | full choir and drums]
@REFRAIN

[Instrumental | reed pipe answered by bright brass]

[Verse 2 | low strings, steady pulse]
beyond headland_cape, | Beyond the headland,
map on my/knee. | a chart on my knee.
ourpl/map here end:pr. | Our chart ends here.
here ourpl/way begin:pr. | Here our passage begins.

[Alto call | soprano answer]
one_num eye shut:imp. | Close one eye.
(two finger:pl above water.) | (Two fingers above the water.)
her/thumb_digit between two star:pl. | Her thumb between two stars.
(daughter, now thy/hand.) | (Daughter, your hand now.)
by space between star:pl | By the space between the stars
sail:pr wepl. | we sail.

[Build | soprano takes the melody]
mother, i both see:pr. | Mother, I see them both.
~Aa… ai… a-a-ai… | ◇
star which descend:pr | Give the setting star

[Chorus | full choir and drums]
@REFRAIN

[Bridge | strings turn, voices divide]
one_num island. | One island.
(one_num island.) | (One island.)
island:pl place:pl change:inf allow:imp. | Let the islands trade places.
two island:pl. | Two islands.
between two island:pl… | Between the two islands…
(sail.) | (A sail!)

[Breakdown | all instruments stop]
in my/eye her/boat. | In my eye, her boat.
in her/eye ourpl/ship. | In her eye, our ship.
on her/thumb_digit… | On her thumb…
(fish:g silver.) | (The silver of a fish.)

[Distant choir | a new voice answers]
for stranger star keep:imp. | Keep a star for the stranger.
(star for whom?) | (A star for whom?)
for wepl. | For us.
her/finger, ourpl/way. | Her finger, our passage.
(her/finger, ourpl/way.) | (Her finger, our passage.)

[Solo belt | no drums]
one_num night in two sky:pl. | One night in two skies.
~Aa… ai… a-a-ai… | ◇
star which descend:pr | Give the setting star

[Final chorus | choirs in counterpoint, soaring soprano]
@REFRAIN
by space between star:pl | By the space between the stars
sail:pr wepl. | we sail.
~Aa… ai… a-a-ai… | ◇
sister give:imp. | Give her a sister!

[Outro | two bare voices, two knocks]
mother, i both see:pr. | Mother, I see them both.
my/hand i withdraw:pr. | I draw my hand away.
daughter, ah daughter. | Daughter, ah daughter.
(here one_num.) | (One here.)
(there one_num.) | (One there.)""".replace('@REFRAIN',refrain)
def unit(line,initial):
    a,meaning=line.split(' | ')
    echo=a.startswith('(')
    a=a.strip('()')
    if a.startswith('~'):
        native=a[1:]
        gloss='Sustained open vowel and ai'
    else:
        result=lang.compile(a.replace('…','.'),initial=initial)
        native=result['text']
        if a.endswith('…'): native=native.rstrip('.')+'…'
        gloss=result['gloss']
    if echo: native='('+native+')'
    return dict(analysis=a,native=native,reading=lang.reading(native),gloss=gloss,meaning=meaning,echo=echo)
pieces=[]
for block in song.split('\n\n'):
    cue,*lines=block.splitlines()
    prev=''
    rows=[]
    for line in lines:
        row=unit(line,not prev or prev.rstrip(')').endswith(('.','?','…')))
        prev=row['reading'];rows.append(row)
    pieces.append(dict(cue=cue,rows=rows))
canonical='\n\n'.join('\n'.join([block['cue']]+[r['reading'] for r in block['rows']]) for block in pieces)
def sung(s):
    return re.sub(r'jzh|ėr|ŧh|ā|ū|ē|ō|ī|Ā|Ū|Ē|Ō|Ī|…',lambda m:{'jzh':'zh','ėr':'er','ŧh':'dh','ā':'ay','ū':'yoo','ē':'ee','ō':'oh','ī':'ai','Ā':'Ay','Ū':'Yoo','Ē':'Ee','Ō':'Oh','Ī':'Ai','…':'…'}[m[0]],s).replace('faywe','fay-weh').replace('Byooorin','Byoo-orin').replace('byooorin','byoo-orin').replace('nabyooor','nabyoo-or').replace('Nabyooor','Nabyoo-or').replace('Lym','Lim').replace('lym','lim')
performance='\n'.join(x if x.startswith('[') else sung(x) for x in canonical.splitlines())
write('Lyrics - Transliteration 7.txt',canonical)
write('Suno lyrics.txt',performance)
write('Style.txt',style)
write('Song ledger.json',json.dumps(pieces,ensure_ascii=False,indent=2))
print(canonical, '\n',len(performance),len(style))
