"""Make the bilingual reading copy from the submitted song and its line ledger."""
from pathlib import Path
from html import escape
import json

folder = Path(__file__).resolve().parent
def load(name):
    return (folder / name).read_text(encoding="utf-8").strip()

ledger = json.loads(load("Song ledger.json"))
form = json.loads(load("Form check.json"))
reference = json.loads((folder.parent / form["reference"]).read_text(encoding="utf-8"))
def replies(song):
    return [[r["echo"] for r in sec["rows"]] for sec in song]
assert replies(ledger) == replies(reference)
assert sum(len(s["rows"]) for s in ledger) == 81
assert sum(sum(section) for section in replies(ledger)) == 20
def lines(song):
    return [len(row["reading"].split()) for sec in song for row in sec["rows"]]
matched = sum(abs(a-b) <= 1 for a,b in zip(lines(ledger),lines(reference)))
assert matched == 73
assert "\n\n".join("\n".join([sec["cue"]] + [r["sung"] for r in sec["rows"]]) for sec in ledger) == load("Suno lyrics.txt")

page = ['''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Melsevar, tūle · Come, Sweetheart</title>
<style>
*{box-sizing:border-box}body{background:#faf7ee;color:#183d39;margin:0;font-family:Georgia,serif}
main{max-width:54rem;margin:auto;padding:clamp(1.1rem,5vw,3.1rem)}
header{border-block:1px solid #afac92;padding-block:2rem}
h1{font-size:clamp(2.35rem,8vw,4.5rem);font-weight:400;margin:.35em 0 .15em;letter-spacing:-.04em}
em{color:#a4442d;font-size:1.4rem}p{line-height:1.55;max-width:39rem}
nav{display:flex;flex-wrap:wrap;gap:.7rem;margin:1.6rem 0 1.1rem}
a{color:#175951;text-underline-offset:.2em}
nav a{background:#174a43;color:#fff9eb;text-decoration:none;padding:.9rem 1.2rem;border-radius:.32rem;font:bold 1rem system-ui}
nav a:hover,nav a:focus-visible{background:#95391f}
small,h2,summary{font:650 .8rem/1.55 system-ui;letter-spacing:.07em}
small,h2{text-transform:uppercase}h2{color:#8e422b;margin-bottom:.8rem}
section{margin:2rem 0;break-inside:avoid}
.verse{display:grid;grid-template-columns:1fr 1fr;column-gap:1.2rem;font-size:clamp(1.05rem,2.35vw,1.2rem);line-height:1.55;overflow-wrap:anywhere}
.verse span+span{color:#54625a}.answer span,.answer span+span{color:#993f29;font-style:italic;padding-left:.85em}
.refrain{background:#e8efe4;border-left:3px solid #40766a;padding:.9rem 1.3rem;margin-inline:-.65rem}.refrain h2{margin-top:0}
footer{padding-top:1rem;border-top:1px solid #afac92}summary{cursor:pointer}footer p{font-size:.98rem}
@media(max-width:620px){.verse{grid-template-columns:1fr;margin:.75rem 0;line-height:1.38}.verse span+span{font-size:.95rem}.refrain{padding:.95rem}}
@media print{body{background:white}nav,footer{display:none}main{padding:0}.verse{grid-template-columns:1fr 1fr;font-size:11pt;margin:0}section{margin:1rem 0}}
</style>
<main><header><small>Vayrshemon &nbsp; / &nbsp; Dance-pop</small>
<h1>Melsevar, tūle</h1><em>Come, Sweetheart</em>
<p>The well is in plain sight through the gate. They take the long way.</p>
<nav aria-label="Listen on Suno">
<a href="https://suno.com/song/b67e296d-ddde-4ca7-9301-a00b6d3ea46f" target="_blank" rel="noopener">▶ &nbsp; Take A &nbsp; · &nbsp; 4:14</a>
<a href="https://suno.com/song/2b1342d4-6b39-4529-883f-805c00dfdd7f" target="_blank" rel="noopener">▶ &nbsp; Take B &nbsp; · &nbsp; 4:19</a></nav>
<small>Vayrshemon &nbsp; / &nbsp; English &nbsp; · &nbsp; <i style="color:#993f29">Replies in italics</i></small></header>''']

for s in ledger:
    kind, direction = s["cue"][1:-1].split(" | ")
    page.append('<section class="{}"><h2>{} &nbsp; · &nbsp; {}</h2>'.format(
        'refrain' if 'chorus' in kind.lower() else 'stanza', escape(kind),escape(direction)))
    for r in s["rows"]:
        page.append('<div class="verse{}"><span>{}</span><span>{}</span></div>'.format(
            " answer" if r["echo"] else "",escape(r["reading"]),escape(r["meaning"])))
    page.append("</section>")
page.append('''<footer><details><summary>From Palila Fāwe to Melsevar, tūle</summary>
<p>The starting point was “The long way to the well,” entry 26 of the Vayrshemon Idiom Inventory. To choose the detour is to ask for more time in somebody’s company. The daughter comes back with a flower. Her mother puts it behind her ear and starts the rhythm again.</p>
<p>I revisited the calls around 0:49 and 0:58 in <a href="https://suno.com/song/b81c3dae-0162-40c2-9269-f9b3c3a2e786">Palila Fāwe II</a>, and the chorus entrance and final harmony in <a href="https://suno.com/song/b8630329-8f89-4cd3-8fcf-22dbd86f17b3">I</a>. In the new arrangement the crowd gets the five syllables of <i>Mel-se-var, tū-le</i> and the soloist gets four in <i>Ai, mel-se-var</i>. The dry heel and the wooden pail give the dancers a beat they can pass to the parents.</p>
<p>All 16 sections have the same line counts and reply positions as the original sheet. Of 81 lines, 73 are within a word of the corresponding line in the earlier lyric. These are written lengths. The actual singers may stretch, repeat or skip words.</p>
<p>The 136 BPM target follows the earlier <a href="../Palila%20fawe/Listening%20study/Listening%20notes.md">listening study</a>. The Suno descriptions suggest a softer close vocal on A and a stronger crowd shout on B. I checked the displayed lyrics of both versions against the submitted copy. I have not auditioned these new performances.</p>
<p><a href="Lyrics%20-%20Transliteration%207.txt">Transliteration</a> · <a href="English.txt">English</a> · <a href="Suno%20lyrics.txt">Singing spellings</a> · <a href="Style.txt">Style prompt</a> · <a href="Form%20check.json">Line comparison</a> · <a href="Song%20ledger.json">Native script and glosses</a></p>
</details><p><small>17 December 2026 &nbsp; · &nbsp; Suno v6-mini</small></p></footer></main></html>''')
(folder / "Listen.html").write_text("\n".join(page),encoding="utf-8")
