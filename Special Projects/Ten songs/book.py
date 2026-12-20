"""Standalone bilingual listening guide with local-only favorite marks."""
from pathlib import Path
from html import escape as h
from base64 import b64encode
from uuid import UUID

HERE = Path(__file__).resolve().parent
PICKS = {
    "01": "Can you sing the hook after the first chorus?",
    "02": "Does the second voice change the meaning of “still”?",
    "03": "Does the end of the count feel like the start of the run?",
    "04": "Can you tell when the teacher takes over?",
    "05": "Does the melody float even when the bass races?",
    "06": "Can you follow the rhythm from one guitar to the other?",
    "07": "Can you hear which singer is carrying the heavy end?",
    "08": "Do the two knocks come back inside the rhythm?",
    "09": "Do the three notes sound different once they carry a name?",
    "10": "Do the singers make you take that last breath with them?"
}


def publish(songs):
    rows = []
    seen = set()
    seconds = 0
    for s,line in zip(songs,(HERE/'takes.txt').read_text().splitlines(),strict=True):
        n,ta,a,tb,b = line.split()
        assert n == s['n']
        buttons = []
        for side,t,key in [('A',ta,a),('B',tb,b)]:
            assert str(UUID(key)) == key and key not in seen
            seen.add(key)
            m,ss = map(int,t.split(':'))
            assert m >= 2 and ss < 60
            seconds += m*60+ss
            label = n + side + ' · ' + s['title'] + ' · ' + t
            buttons.append(f'<span class="take"><a href="https://suno.com/song/{key}" target="_blank" rel="noopener" aria-label="Open {h(label)} on Suno">▶ &nbsp;{side} &nbsp; {t}</a>'
                           f'<button class="mark" data-key="{key}" data-label="{h(label)}" aria-pressed="false" aria-label="Favorite {h(label)}">♡</button></span>')
        lines = []
        for block in s['sections']:
            lines.append('<h4>'+h(block['cue'][1:-1].replace(' | ',' · '))+'</h4>')
            for r in block['rows']:
                css = 'line reply' if r['echo'] else 'line'
                lines.append(f'<div class="{css}"><div><span class="script" aria-hidden="true">{h(r["native"])}</span>{h(r["reading"])}</div><i>{h(r["meaning"])}</i></div>')
        rows.append(f'''<article id="song{n}">
        <header><div class="number">{n}</div><div><div class="genre">{h(s['genre'])}</div>
        <h2>{h(s['title'])} <i>{h(s['english'])}</i></h2></div>
        <div class="links">{''.join(buttons)}</div></header>
        <p>{h(s['aim'])}</p>
        <div class="ear">{h(PICKS[n])}</div>
        <details><summary>Words &amp; translation</summary>
        <p class="source">Inspiration &nbsp;·&nbsp; {h(s['source'])}</p>
        {''.join(lines)}</details>
        <details><summary>Submitted style &amp; singing text</summary>
        <p>{h(s['style'])}</p><pre>{h(s['lyrics'])}</pre></details></article>''')
    font=b64encode((HERE.parents[1]/'data/runtime-fonts/Thimfora_79.ttf').read_bytes()).decode()
    page=(HERE/'listening.template').read_text(encoding='utf8')
    duration=f'{seconds//3600} h {seconds//60%60} min {seconds%60} s'
    page=page.replace('@SONGS@','\n'.join(rows)).replace('@FONT@',font).replace('@TIME@',duration)
    (HERE/'Listen.html').write_text(page,encoding='utf8',newline='\n')
    print(len(seen),'recordings',duration)
