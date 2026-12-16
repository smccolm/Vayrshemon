"""Ship the video pair, offline controls and separate, inspectable performance transcripts."""
from align import *
import library
def timestamp(t):
    h,rest=divmod(round(t*1000),3600000);m,rest=divmod(rest,60000);s,f=divmod(rest,1000)
    return f'{h:02d}:{m:02d}:{s:02d}.{f:03d}'
def main():
    s=[load(here/f'{i}.json')for i in range(2)]
    notes=['# Song Engine · Palila fāwe','', 'Listening and timing review on 15 December 2026 in Whitehorse.','',
    'The two full-length v6-mini downloads were auditioned from the first sound to the last. The videos use the original stereo mixes. Voices mode plays a local UVR estimate. The waveform and log sonogram always describe the full mix, from 45 Hz to 16 kHz in the sonogram.','',
    'I used repeated listening, vocal isolation, slowed excerpts and audible time markers. I cut the vocals again at the proposed boundaries and listened for clipped consonants and misplaced vowels. These are estimates of perceived onsets. A long melisma can have several attacks and a choir can obscure an individual word. The closed vocabulary and grammar in the authored ledger guided the readings. The performance controls line order, repetition and timing. A word in the submitted sheet alone does not earn a cue.','',
    'Native forms use Thimfora 79. Linked words stay together. Shared compounds point to one gloss or English segment where appropriate. English follows English word order. Two simultaneous parts get independent highlights. Open vowels, humming and cuts to individual syllables are transcribed as audible gestures. The line sheets use ordinary Roman spelling for recognizable words and keep audible substitutions where I can distinguish them.','',
    'I compared sound neighbors within the song with the reciprocal lexicon and the parallel phrases in the two performances. A reading judged more likely than not appears directly in the gloss and English. The percentages below are my editorial estimates of the best contextual match, not calibrated recognizer scores. A wordless sound has no implied missing sentence. These judgments are kept off screen.','',
    'One important distinction concerns Palina. In the opening of II the n and the response to Mela point toward Pelena. Palila is closer by spelling alone. In the rapid rhythmic cuts later, the return of the title favors Palila. The two decisions use the same principle, combining the heard consonants and the immediate musical exchange.','',
    'I could not establish a whole Būorin tē falib, the second fish-silver answer, the full invitation to the daughter, or a separate Enifelen in either take. I retains Tē lym and II goes directly into the route. The second title answer in the middle refrain gives way to instruments in both. No missing line is supplied just to complete the story.','']
    for i,song in enumerate(s):
        notes+=['## Take '+song['roman'],'',f"[Original recording](https://suno.com/song/{song['uid']}) · {len(song['rows'])} lines and {sum(len(row['words']) for row in song['rows'])} timed words or vocal gestures.",'',
        '| First attack | Heard | Nearest reading | Confidence | Why |','|---|---|---|---|---|']
        listed=set()
        for row in song['rows']:
            for word in row['words']:
                if 'confidence'in word:
                    key=word['cols'][1],word['nearest'],word['confidence']
                    if key in listed:continue
                    listed.add(key)
                    notes.append(f"| {timestamp(word['a'])[3:11]} | {key[0]} | {key[1]} | {key[2]}% | {word['why']} |")
        notes+=['']
    (engine/'Listening record.md').write_text('\n'.join(notes)+'\n',encoding='utf8')
    library.publish(engine,engine,library.project(engine/'Song.json'),s)
if __name__=='__main__':main()
