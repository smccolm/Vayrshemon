"""Build and verify an offline Song Engine player from reviewed performance transcripts."""
from pathlib import Path
import argparse,sys,tempfile,json,subprocess as sp,zipfile
from PIL import Image
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'Source'))
import library as lib
from acoustics import probe

MOVEMENTS={'stars':1,'loom':2,'snow':3,'honey':5,'echo':6,'rain':8,'reeds':9,
           'summer':10,'winter':11,'spring':12}

def inputs(root,cfg):
    songs=[]
    for take in cfg['takes']:
        song=lib.read(root/take['transcript'])
        if song.get('audioHash') and lib.sha(root/take['audio'])!=song['audioHash']:
            raise ValueError('Recording changed since the timing review of '+take['id'])
        songs.append(song)
    return songs

def prepare(cfg,take,data,original,work):
    import acoustics,render
    movement=take.get('movement','sunset')
    if movement!='sunset' and movement not in MOVEMENTS:
        raise ValueError('Unknown movement: '+str(movement))
    i=take.get('palette',0)
    if i not in (0,1):raise ValueError('Use palette 0 or 1')
    if movement!='sunset':i=0
    length=acoustics.analyse(original,i,work)
    meta={k:cfg[k] for k in ('title','scriptTitle','artist','language','subtitle') if k in cfg}
    song=dict(title=cfg['title']+' '+take['id'],roman=take['id'],length=length,design=meta,
              audioHash=lib.sha(original),rows=data['rows'],pages=data['pages'],outro=take.get('outro',length))
    if movement!='sunset':
        song.update(visual=MOVEMENTS[movement],movement=movement)
        meta.setdefault('scriptTitle','')
        meta.setdefault('subtitle','')
    if 'uid' in data:song['uid']=data['uid']
    if 'length' in data and abs(length-data['length'])>.002:raise ValueError('Transcript duration mismatch')
    if set(meta.get('scriptTitle',''))-render.glyphs:raise ValueError('Check scriptTitle against Thimfora 79')
    for row in song['rows']:
        row.update(a=row['words'][0]['a'],b=row['words'][-1]['b'])
        for j,w in enumerate(row['words']):
            w.pop('boxes',None);w.setdefault('kind','word');w.setdefault('order',j)
            missing=set(w['cols'][0])-render.glyphs
            if missing:raise ValueError('Missing Thimfora glyphs '+str(missing))
    for pg in song['pages']:
        pg.update(a=min(song['rows'][r]['a']for r in pg['rows']),b=max(song['rows'][r]['b']for r in pg['rows']))
    lib.validate(song)
    first=song['pages'][0]['a'];last=song['pages'][-1]['b']
    if not last<=song['outro']<=length:raise ValueError('Coda must follow the last vocal and begin by the end of the recording')
    take.setdefault('cardFrame',max(0,int(min(first-2.2,5.8)*30)))
    if take['cardFrame']!=0 and not 0<take['cardFrame']/30<first-2.15:raise ValueError('Choose a card before the 2.15 second opening dissolve')
    for layer in ['voices','backing']:
        if take.get(layer):
            f=Path(take[layer]);info=probe(f)
            track=next(t for t in info['streams']if t['codec_type']=='audio')
            if track['codec_name']!='mp3' or abs(float(track['duration'])-length)>.15:
                raise ValueError('Use a full-length, time-aligned MP3 for '+layer)
    song['measurements']=dict(acoustics.loudness(original),hookAnchors=take.get('hooks',[]))
    tags=probe(original)['format'].get('tags',{})
    song['embedded']=next((v for k,v in tags.items() if k.lower().startswith('lyrics')),'')
    return song

def build(config,dest,separate):
    from render import Film,encode
    from verify import inspect_film
    import acoustics
    cfg=lib.project(config);root=config.parent
    data=inputs(root,cfg)
    if dest.exists():raise FileExistsError('Use an unused output directory for the new edition')
    if BASE/'Archive - Never Delete' in dest.parents:raise ValueError('Choose a working folder outside the archive')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='song-',dir=dest.parent)as tmp:
        work=Path(tmp);stage=work/'edition';stage.mkdir()
        (stage/'Source').mkdir()
        songs=[]
        for i,(take,rows) in enumerate(zip(cfg['takes'],data,strict=True)):
            ident=take['id'];original=root/take['audio']
            print('Preparing',ident,original.name,flush=True)
            if separate and not (take.get('voices') or take.get('backing')):
                acoustics.separate(original,work,take)
            for k in ['voices','backing']:
                if take.get(k):take[k]=str(root/take[k])
            song=prepare(cfg,take,rows,original,work)
            movie=stage/(cfg['fileTitle']+' '+ident+'.mp4')
            if song.get('visual') in (10,11,12):
                sys.path.insert(0,str(BASE/'Mountains'))
                from alpine import Alpine
                film=Alpine(song,work)
            elif 'visual' in song:
                sys.path.insert(0,str(BASE/'Seven'))
                from film import Film as MovementFilm
                film=MovementFilm(ident,song,work,original)
            else:
                film=Film(take.get('palette',0),song,work)
            encode(film,original,movie,work)
            errors=inspect_film(song,movie,original,stage/'Source'/f'checks-{i}.json',i,movie.name)
            if errors:raise ValueError('Highlight mismatch '+str(errors[:3]))
            lib.tofile(stage/'Source'/f'{i}.json',json.dumps(song,indent=1,ensure_ascii=False))
            # A re-render gets a frame from its own encoded film.
            take.pop('card',None)
            songs.append(song)
        lib.publish(root,stage,cfg,songs)
        check(stage)
        stage.rename(dest)
    print('Open',dest/'Song Engine.html')

def check_card(root,s):
    movie=root/s['movie']
    raw=sp.check_output(['ffmpeg','-v','error','-i',str(movie),'-an','-vf',f"select=eq(n\\,{s['cardFrame']})",
                         '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    with Image.open(root/s['files']['card'])as img:
        assert img.size==(1920,1080) and img.convert('RGB').tobytes()==raw,'Card differs from selected frame'

def check(root):
    js=(root/'Performances/cues.js').read_text(encoding='utf8')
    album,items=js.removesuffix(';\n').split(';\nconst takes=')
    album=json.loads(album.removeprefix('const album='));songs=json.loads(items)
    files={'Song Engine.html','Source/player.css','Source/controls.js','Performances/cues.js','Performances/Thimfora_79.ttf'}
    files.update(album[k] for k in ('bundle','notes') if k in album)
    for i,s in enumerate(songs):
        source=lib.read(root/'Source'/f'{i}.json')
        lib.validate(source)
        for key in ('pages','scenes','length','screenEnd','roman','title','audioHash'):
            assert s[key]==source[key],key
        for row,src in zip(s['rows'],source['rows'],strict=True):
            for a,b in zip(row['words'],src['words'],strict=True):
                assert a=={k:v for k,v in b.items() if k!='confidence'}
        receipt=lib.read(root/'Source'/f'checks-{i}.json')
        movie=root/s['movie'];count=sum(len(r['words'])for r in s['rows'])
        assert receipt['sha256']==lib.sha(movie) and receipt['file']==movie.name
        assert not receipt['problems'] and receipt['uniqueCuesChecked']==count
        assert abs(float(receipt['streams'][0]['duration'])-s['screenEnd'])<=1/30
        files.update(s['files'].values())
        for key in ['voice','backing','rehearsal']:
            if key not in s['files']:continue
            info=probe(root/s['files'][key])
            assert abs(float(info['format']['duration'])-s['length'])<.15,(key,s['title'])
        for k in ['hooks','commentary']:
            points=s.get('measurements',{}).get('hookAnchors',[])if k=='hooks'else [a for a,*_ in s.get(k,[])]
            assert all(0<=a<s['length']for a in points)
        assert (root/s['files']['sheet']).read_text(encoding='utf-8-sig').count('\n')==len(s['rows'])+1
        check_card(root,s)
        from verify import check_opening
        check_opening(movie,source)
        bars=0
        if 'score'in s:
            m=s['score']
            for line in m['lines']:
                assert line['first']==bars and all(a<b for a,b in zip(line['x'],line['x'][1:]))
                files.add(line['src']);bars+=len(line['x'])-1
                with Image.open(root/line['src'])as img:
                    assert img.size==(line['width'],line['height']);img.verify()
            assert len(m['counts'])==bars==len(m['bars'])-1
            assert sum(m['counts'])+1==len(m['beats']) and abs(m['bars'][-1]-s['length'])<.002
        print(s['title'],len(s['rows']),'lines,',count,'cues,',bars,'measures, frame',s['cardFrame'],'matched')
    if (root/'Performances/catalog.js').exists():files.add('Performances/catalog.js')
    if root==BASE:
        import collection
        collection.check(root,files,check_card)
    for f in files:
        path=(root/f).resolve()
        assert path.is_relative_to(root) and path.is_file() and path.stat().st_size>0,path
    if root==BASE:
        cfg=lib.project(BASE/'Song.json');inputs(BASE,cfg)
        sp.run(['node','Source/test_controls.cjs'],cwd=root,check=True)
    print('Verified',len(files),'offline assets')
    return sorted(files)

def main():
    if not __debug__:raise RuntimeError('Validation requires Python without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    c=subs.add_parser('check',help='Verify player assets, cards and film receipts')
    c.add_argument('folder',type=Path,nargs='?',default=BASE)
    c.add_argument('--motion',action='store_true',help='Also decode the installed mountain flights and village reflections')
    subs.add_parser('catalog',help='Refresh the song selector from reviewed releases')
    subs.add_parser('refresh',help='Rebuild player assets from the reviewed films and scores')
    b=subs.add_parser('build',help='Render a project into a fresh folder')
    b.add_argument('project',type=Path);b.add_argument('--output',type=Path,required=True)
    b.add_argument('--separate',action='store_true',help='Use the local UVR model when both audio layers are absent')
    z=subs.add_parser('pack',help='Zip only the files needed to play the edition offline')
    z.add_argument('zip',type=Path);z.add_argument('--folder',type=Path,default=BASE)
    args=parser.parse_args()
    if args.command=='build':build(args.project.resolve(),args.output.resolve(),args.separate)
    if args.command=='check':
        if args.motion and args.folder.resolve()!=BASE:
            parser.error('--motion checks the main collection. Omit the standalone folder.')
        check(args.folder.resolve())
        if args.motion:
            for script in [['Mountains/decoded_flight.py','--installed'],['Seven/check_tide.py']]:
                sp.run([sys.executable,'-X','utf8',*script],cwd=BASE,check=True)
    if args.command in ('refresh','catalog'):
        import collection
        if args.command=='refresh':
            cfg=lib.project(BASE/'Song.json')
            lib.publish(BASE,BASE,cfg,inputs(BASE,cfg))
        collection.refresh(BASE)
        check(BASE)
    if args.command=='pack':
        root=args.folder.resolve();files=check(root)
        with zipfile.ZipFile(args.zip,'x',compression=zipfile.ZIP_STORED)as out:
            for f in files:out.write(root/f,f)
        with zipfile.ZipFile(args.zip)as z:assert z.testzip() is None
        print(args.zip)
if __name__=='__main__':
    # Windows pipes may use a legacy encoding that cannot print Vayrshemon titles.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main()
