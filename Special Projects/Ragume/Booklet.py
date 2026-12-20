"""Make the companion to Palila Fāwe using the same layout and embedded Thimfora font."""
from pathlib import Path
from html import escape as esc
from html.parser import HTMLParser
import base64
import json
from fontTools.ttLib import TTFont

out = Path(__file__).resolve().parent
root = out.parents[1]
def read(name):
    return (out/name).read_text(encoding='utf8').strip()

font_path = root/'data/runtime-fonts/Thimfora_79.ttf'
glyphs = set(map(chr, TTFont(font_path).getBestCmap()))
css = read("Booklet.css").replace("BASE64",base64.b64encode(font_path.read_bytes()).decode())
song = json.loads(read("Song ledger.json"))
links = [('A','4:25','64e09143-463c-45bf-89d1-e93bb5241e0d'),
         ('B','3:27','3839cb6c-2ed1-44d0-8ab2-5aab4a0660d3')]
takes = ''.join(f'<a target="_blank" rel="noopener" href="https://suno.com/song/{uid}">▷ &nbsp; Take {label} · {duration} <small>Suno</small></a>' for label,duration,uid in links)
parts = []
for section in song:
    rows = []
    for line in section['rows']:
        native = line['native'].strip('()').replace('…','...').replace('-',' ')
        assert set(native)<=glyphs,(native,set(native)-glyphs)
        kind = 'row answer' if line['echo'] else 'row'
        rows.append(f'<div class="{kind}"><div><div class="native" aria-hidden="true">{esc(native)}</div><div class="roman">{esc(line["reading"])}</div></div><div class="meaning">{esc(line["meaning"].strip("()"))}</div></div>')
    cue = section['cue'].strip('[]').replace(' | ',' · ')
    parts.append(f'<section><div class="cue">{esc(cue)}</div>{"".join(rows)}</section>')
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ragume · Grow</title><style>{css}</style></head><body>
<header><div><div class="caps">Vayrshemon &nbsp; / &nbsp; A journey to a new land</div>
<div class="native" aria-hidden="true">Ragume</div><h1>Ragume &nbsp;·&nbsp; <i>Grow</i></h1>
<p>“Mother, I can smell the earth.”</p><div class="takes">{takes}</div></div></header>
<nav><div><a href="#words">Lyrics</a><a href="#prompt">Suno score</a>
<label><input id="hide" type="checkbox"> Hide English</label>
<label><input id="roman" type="checkbox"> Hide Thimfora</label></div></nav>
<main><h2 id="words">The crossing</h2>
<p>A mother closes her daughter’s hand around an apple seed. Listen for the moment the hand opens. The indented lines are the answering voices.</p>
{"".join(parts)}
<h2 id="prompt">Suno score</h2>
<p><i>Ragume</i> means “Grow.” At sea the traveler sings to the seed in her hand. Under the branches she sings the same words to her daughter.</p>
<p>The plucked chords and quick calls come from <i>Wake the Day</i>. The answering women and the rhythm tapped on a hull come from <i>Palila Fāwe</i>. In the score, the soprano holds the last vowel of <i>pelena</i> while the chorus starts again.</p>
<p>Suno v6-mini · Advanced · female vocals · automatic duration · normal variety · Weirdness 50% · Style Influence 50% · Max Mode and personalization off. The score shows the submitted instructions. The recordings can differ in tempo, phrasing and text.</p>
<details><summary>Style and arrangement</summary><p>{esc(read('Style.txt'))}</p></details>
<details><summary>Singing spellings and section cues</summary><p>For the singer, <i>Ragume</i> is written <i>Ra-gu-meh</i> to keep the last vowel audible.</p><pre>{esc(read('Suno lyrics.txt'))}</pre></details>
<footer>17 December 2026 · Thimfora 79 · Transliteration 7 · English</footer></main></body></html>'''
assert page.count('class="roman"')==66 and page.count('class="row answer"')==17
assert page.count('https://suno.com/song/')==2 and page.count('<section>')==15
HTMLParser().feed(page)
(out/'Ragume.html').write_text(page,encoding='utf8')
print("Verified the Thimfora glyphs, 66 lines with 17 replies, 15 sections and both take links.")
