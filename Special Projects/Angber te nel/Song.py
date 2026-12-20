"""Rebuild the local prompt and the parallel readings from the project lexicon."""
from pathlib import Path
from base64 import b64encode
from html import escape
import json
import re
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))

from tools.dictionary_lexicon import language_set
from tools.astronomical_register import load_into as astronomy
from tools.bacon_register import load_into as bacon

STYLE = """Ethereal Celtic chamber folk lullaby in G major, rocking 6/8, dotted quarter = 56. Two adult women. A clear, close soprano remembers her childhood. A warm low alto sings the first chorus to her daughter. Sing to the one person beside you, with a little smile in the tone. Let us hear the breath before the answer. A gut-strung harp rocks between two notes. Low cello enters like a hum. On Tee nel, many soft takes of the same female voice open into wide three-part harmony. Keep the lead near and the answering voices far away in a long dark hall. Pure steady vowels, gentle consonants, a trace of late vibrato. After the question leave a whole bar empty. The daughter sings the same tune back to her mother. Grow softer as the choir grows. End with voices alone. Hold the vowel of nel for four seconds, high C settling to B over a low G. Release the L together. Let the room ring."""

EXCLUDE = "Drums, dramatic risers, belting, operatic vibrato, spoken narration"

# The two addresses occupy the same three notes. Keep the musical instructions
# outside the sung lines. The only parenthetical words are the choir's replies.
SONG = """[Intro | close soprano]
mother, come:imp. | Mother, come.
softly, mother. | Softly, Mother.
moon sleep:pr | The moon is sleeping
in kjv_bucket. | in the pail.

[Verse 1 | soprano and harp]
on thy/thumb_digit, | On your thumb,
fish:g silver. | the silver of a fish.
my/hand on thy/hand. | My hand on your hand.
for wash:inf | For the washing
other:m kjv_bucket thou take:pa. | you took another pail.

[Chorus | mother, warm alto]
sleep:imp, sleep:imp, daughter. | Sleep, sleep, daughter.
(sleep:imp, daughter.) | (Sleep, daughter.)
water for i, | The water for me,
moon for thee. | the moon for you.
(for thee.) | (For you.)

[Refrain | layered female voices]
water for i, | The water for me,
moon for thee. | the moon for you.
(for thee…) | (For you…)

[Interlude | harp answers the voices]

[Verse 2 | grown daughter, soprano]
now, mother, | Now, Mother,
silver in thy/hair. | silver in your hair.
thy/head on my/knee. | Your head on my knee.
thy/hand on my/hand. | Your hand on my hand.
outside door, | Outside the door,
two kjv_bucket:pl. | two pails.
one_num eye thou open:pr. | You open one eye.

[Bridge | mother alone, smiling]
and moon? | And the moon?

[One bar of silence]

[Daughter | unaccompanied]
here, mother. | Here, Mother.
here, in water. | Here, in the water.

[Chorus | daughter, same melody]
sleep:imp, sleep:imp, my/mother. | Sleep, sleep, my mother.
(sleep:imp, my/mother.) | (Sleep, my mother.)
water for i, | The water for me,
moon for thee. | the moon for you.
(for thee.) | (For you.)

[Outro | voices alone, very soft]
water for i, | The water for me,
moon for thee. | the moon for you.
(for thee…) | (For you…)
for thee… | For you…"""

# The phonetic cues are a performance aid for this prompt only. Preserve the
# unaltered compiler output, including the apostrophes, in the ledger.
SUNG = {
    'Seshe': 'Seh-sheh', 'seshe': 'seh-sheh',
    'Āngbēr': 'Ayng-beer', 'āngbēr': 'ayng-beer',
    'Yemsē': 'Yem-see', 'yemsē': 'yem-see',
    'tūle': 'tyoo-leh', 'seshowya': 'seh-show-ya',
    'yemsēborel': 'yem-see-bo-rel', 'yemsēborelun': 'yem-see-bo-re-lun',
    'ūztizya': 'yooz-tiz-ya', 'āelowya': 'ay-el-ow-ya',
    'darāel': 'dar-ay-el', 'Oich': 'Oych',
}


def sung(line):
    cue = re.sub(r'[^\W\d_]+', lambda m: SUNG.get(m[0], m[0]), line)
    cue = cue.translate(str.maketrans({'ē':'ee', 'Ē':'Ee', 'ā':'ay', 'ū':'yoo'}))
    # A breath before the verb keeps the full clause together in the reading.
    return cue.replace('bo-rel nel yooz-tiz-ya.', 'bo-rel\nnel yooz-tiz-ya.')


def compile_song():
    lang, earlier = language_set()
    lang.lexicon = {**earlier.lexicon, **lang.lexicon}
    astronomy(lang)
    bacon(lang)
    pieces = []
    for stanza in SONG.split('\n\n'):
        cue, *lines = stanza.splitlines()
        block = {'cue':cue, 'rows':[]}
        initial = True
        for line in lines:
            analysis, meaning = line.split(' | ')
            echo = analysis.startswith('(')
            analysis = analysis.strip('()')
            result = lang.compile(analysis.replace('…','.'), initial=initial)
            native = result['text']
            if analysis.endswith('…'):
                native = native.removesuffix('.') + '…'
            initial = native.endswith(('.', '…', '?'))
            if echo:
                native = '(' + native + ')'
            reading = lang.reading(native)
            block['rows'].append(dict(analysis=analysis, native=native, reading=reading,
                                      gloss=result['gloss'], meaning=meaning, echo=echo,
                                      sung=sung(reading)))
        pieces.append(block)
    title = lang.compile('moon for thee', initial=True)['text']
    return pieces, title, lang.reading(title)


def write(name, text):
    (OUT/name).write_text(text.rstrip()+'\n', encoding='utf-8', newline='\n')


def prompt_page(blocks, native_title, title):
    fields = [
        ('title', 'Title', title),
        ('styles', 'Styles', STYLE),
        ('exclude', 'Exclude · optional', EXCLUDE),
        ('lyrics', 'Lyrics', (OUT/'Suno lyrics.txt').read_text(encoding='utf8').strip()),
    ]
    page = (OUT/'prompt.template').read_text(encoding='utf8')
    font = (ROOT/'data/runtime-fonts/Thimfora_79.ttf').read_bytes()
    page = page.replace('@FONT@', b64encode(font).decode('ascii'))
    page = page.replace('@NATIVE@', escape(native_title))
    controls = []
    for key, label, value in fields:
        controls.append(f'<section><div class="bar"><h2>{label}</h2>'
                        f'<button data-for="{key}">Copy {label.split()[0].lower()}</button></div>'
                        f'<pre id="{key}" tabindex="0">{escape(value)}</pre></section>')
    sheet = []
    for b in blocks:
        sheet.append('<section><h3>'+escape(b['cue'][1:-1].replace(' | ', ' · '))+'</h3>')
        for r in b['rows']:
            cls = 'row echo' if r['echo'] else 'row'
            sheet.append(f'<div class="{cls}"><div><div class="native">{escape(r["native"])}</div>'
                         f'{escape(r["reading"])}</div><i>{escape(r["meaning"])}</i></div>')
        sheet.append('</section>')
    write('The Moon for You.html', page.replace('@FIELDS@','\n'.join(controls))
          .replace('@SHEET@','\n'.join(sheet)))


if __name__ == '__main__':
    blocks, native_title, title = compile_song()
    for key, name in [('reading','Lyrics - Transliteration 7.txt'), ('sung','Suno lyrics.txt'),
                      ('meaning','English.txt')]:
        text = '\n\n'.join('\n'.join([b['cue']] + [r[key] for r in b['rows']]) for b in blocks)
        print(name, len(text))
        write(name, text)
    write('Style.txt', STYLE)
    write('Exclude.txt', EXCLUDE)
    write('Song ledger.json', json.dumps(blocks, ensure_ascii=False, indent=2))
    prompt_page(blocks, native_title, title)
    print('Style', len(STYLE))
