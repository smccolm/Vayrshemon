"""Build the offline song selector from the approved films and reviewed readings."""
import csv
from urllib.parse import unquote
import library as lib

# Zero-based card frames. Keep the snowflake cut's own poster.
FRAMES={'12':150,'19':150,'15':144,'10':150,'16':0,'09':0,'20':150}
MOUNTAINS=('09','14','19')

def text(path):
    return path.read_text(encoding='utf-8-sig').strip()

def entry(root,number,series='Seven'):
    single=number is None
    folder=root/'My Sky' if single else root/series/'Performances'/number
    base=folder.relative_to(root).as_posix()+'/'
    song=lib.read(folder/('Performance.json' if single else 'performance.json'))
    lib.validate(song)
    design=song['design']
    album={k:design[k] for k in ['artist','language','title','subtitle']}
    movie='Naraphim - '+song['title']+'.mp4'
    if single:
        sources=root.parent/'Special Projects/Beyond Ragume/02'
        album.update(notes='My Sky/Listening notes.md',
                     source=text(sources/'Suno lyrics.txt'),canonical=text(sources/'Lyrics - Transliteration 7.txt'),
                     style=text(sources/'Style.txt'))
        fields=dict(movie=movie,card=base+'Rô’nabūor - Video Card.png',sheet=base+'Timed lyrics.tsv')
        receipt=folder/'Film checks.json'
        audio=root/'mp3s'/'Naraphim - Rô’nabūor.mp3'
        card=90
    else:
        submitted=lib.read(folder/'submitted.json')
        assert submitted['title']==song['title'] and submitted['n']==number
        album.update(notes=series+'/Listening notes.md',source=submitted['lyrics'],style=submitted['style'],
                     canonical='\n\n'.join('\n'.join(r['reading'] for r in part['rows'])
                                           for part in submitted['sections']))
        fields=dict(movie=movie,card=base+'card.png',sheet=base+'lyrics.tsv',subs=base+'lyrics.vtt')
        receipt=folder/'check.json'
        audio=root/'mp3s'/(movie[:-4]+'.mp3')
        card=lib.read(folder/'Song.json')['takes'][0]['cardFrame'] if series=='Mountains' else FRAMES[number]
    with (root/fields['sheet']).open('r',encoding='utf-8-sig',newline='') as f:
        for line,row in zip(csv.DictReader(f,delimiter='\t'),song['rows'],strict=True):
            assert (float(line['Start']),float(line['Release']))==(row['a'],row['b'])
            if not single:
                assert line['Cue']==row['key']
                for c,k in enumerate(('Native (Thimfora 79)','Reading','Construction gloss','English')):
                    assert line[k]==(' · ' if c==2 else ' ').join(t for t,_ in lib.order(row,c))
            row['submitted']=line['Submitted spelling' if single else 'Submission']
            for w in row['words']:w.pop('confidence',None)
    song.update(files=fields,movie=movie,language=design['language'],cardFrame=card)
    return dict(album=album,takes=[song]),receipt,audio

def records(root):
    for number in [None,*FRAMES]:
        yield entry(root,number)
    for number in MOUNTAINS:
        yield entry(root,number,'Mountains')

def script(items):
    return 'const catalog='+lib.encoded(items)+';\n'

def refresh(root):
    lib.tofile(root/'Performances/catalog.js',script([item for item,_,_ in records(root)]))

def check(root,files,check_card):
    import json
    entries=list(records(root))
    expected=script([item for item,_,_ in entries])
    assert (root/'Performances/catalog.js').read_text('utf8')==expected,'Run song_engine.py catalog'
    playlist=(root/'Seven/tracks.js').read_text('utf8').strip()
    tracks=json.loads(playlist.removeprefix('const tracks = ').removesuffix(';'))
    assert [t['id'] for t in tracks]==list(FRAMES)
    for (item,receipt,audio),track in zip(entries,[None,*tracks]+[None]*len(MOUNTAINS),strict=True):
        song=item['takes'][0]
        report=lib.read(receipt)
        movie=root/song['movie']
        assert movie.name==report['file'] and lib.sha(movie)==report['sha256'],movie
        assert lib.sha(audio)==song['audioHash'],audio
        cues=sum(len(row['words']) for row in song['rows'])
        assert not report['problems'] and report['uniqueCuesChecked']==cues
        check_card(root,song)
        files.update(song['files'].values())
        files.add(item['album']['notes'])
        if track:
            assert (root/'Seven'/unquote(track['video'])).resolve()==movie.resolve()
            assert track['id']==song['number'] and track['seconds']==song['length']
            assert track['rows']==[[row['a'],row['b'],*[' '.join(t for t,_ in lib.order(row,c))
                                   for c in [1,3]]] for row in song['rows']]
        from verify import check_opening
        check_opening(movie,song)
        print(song['title'],len(song['rows']),'lines,',cues,'cues, frame',song['cardFrame'],'matched')
    files.update(['Seven/Play Seven.html','Seven/tracks.js','My Sky/Play My Sky.html'])
