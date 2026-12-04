"""Check the independent dictionary refresh against both the prior index and Riemann."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageOps
from PySide6.QtWidgets import QApplication

from Reader import storage
from Reader.render import Engine,read_image
from tools.conventional_reference import edition,reference_nodes
from tools.conventional_reference_proof import printed_pages,spread_pages
from tools.dictionary_corpus import sha
from tools.dictionary_lexicon import load_gzip
from tools.riemann_dictionary import ALIASES,ARTICLES,REGISTER,ROOT,STAGE


def articles(directory,num):
    js=(directory/'Index data'/f'articles-{num:02}.js').read_text('utf8')
    return json.loads(js.partition('=')[2].removesuffix(';'))


def verify():
    book=edition('dictionary');root=book.work.parent
    old=ROOT/'Saves/Vayrshemon Dictionary'
    assert root.resolve()!=old.resolve()
    pub=json.loads((book.work/'publication.json').read_bytes())
    baseline=json.loads((old/'Working/publication.json').read_bytes())
    intake=load_gzip(book.work/ARTICLES.name);senses=intake['entries']
    nodes=reference_nodes('dictionary')
    output=STAGE/'proofs';output.mkdir(exist_ok=True)
    inherited=0;coverage=set();checks={}
    protected=sum(len(r['definitionNumbers'])+len(r['exampleNumbers']) for r in senses.values())
    selected={'math_absorbed','math_trace_character','math_normalized_scalar_modulus','math_absolute_value',
              'math_logarithm','math_name_riemann','math_thousandth'}
    catalogue=json.loads((book.work/'volumes.json').read_bytes())
    ranges=json.loads((book.work/'complete-pdf.json').read_bytes())['volumes']
    old_index={}
    for v in range(1,baseline['progressiveVolumes']+1):
        for word,values in articles(old,v).items():
            assert word not in old_index
            old_index[word]=values
    pdf=book.folders['print']/(book.title+' - Duplex Print.pdf')
    assert sha(pdf)==pub['pdfSha256'] and sha(book.folders['print']/(book.title+'.vay'))==pub['printedSha256']
    def render(page,path):
        subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-r','96','-singlefile','-png',str(pdf),str(path)],check=True)
    render(1,output/'printed-title')
    bound_native=book.folders['print']/(book.title+'.vay')
    bound_reader=Engine(storage.build(bound_native)['cache'])
    read_image(bound_reader.render(1,'white','one',1)['path']).save(str(output/'native-title.png'))
    bound_reader.index.close()
    def ink_box(path):
        with Image.open(path) as image:
            return ImageOps.invert(image.convert('L')).point(lambda value:255 if value>65 else 0).getbbox()
    assert max(abs(a-b) for a,b in zip(ink_box(output/'printed-title.png'),ink_box(output/'native-title.png')))<=2
    pictures=[('Engraved dictionary title',output/'printed-title.png')]
    for meta,span in zip(catalogue,ranges,strict=True):
        n=meta['number']
        current=articles(root,n)
        samples=[]
        for i in meta['headIDs']:
            data=current[str(i)]
            previous=old_index.pop(str(i),[])
            assert data[:len(previous)]==previous,(n,i)
            inherited+=len(previous)
            for j,r in enumerate(nodes[i]['reads']):
                for key in r.get('registerKeys',[]):
                    assert key not in coverage
                    coverage.add(key)
                    wanted=senses[key]
                    assert wanted['example'] in data[j][1] and wanted['exampleEnglish'] in data[j][3]
                    assert r['definition']==data[j][0] and r['meaning']==data[j][2]
                    if key in selected:samples.append((key,f'w{i}.{j}x',wanted['example']))
        if not samples:continue
        ledger=load_gzip(book.stage/'volumes'/f'{n:02d}.json.gz')
        native=book.folders['progressive']/(meta['name']+'.vay')
        progressive=spread_pages(native,ledger['rows'])
        number_rows=[r for r in ledger['print'] if r.get('numberSpans')]
        printed=printed_pages(book.folders['print']/native.name,number_rows=number_rows)
        engine=Engine(storage.build(native)['cache'])
        for key,k,example in samples:
            p=progressive[k]
            phys=span['firstPhysicalPage']+printed[k]-span['sourceFirstPhysicalPage']
            render(phys,output/(key+'-print'))
            for side,pg in [('left',p),('right',p+1)]:
                raster=read_image(engine.render(pg,'white','two',1)['path'])
                raster.save(str(output/(key+'-'+side+'.png')))
            checks[key]=dict(volume=n,progressivePages=[p,p+1],physicalPrintPage=phys,
                             exampleSha256=hashlib.sha256(example.encode()).hexdigest())
            pictures.extend([(key+' / '+view,output/(key+'-'+view+'.png')) for view in ('left','right','print')])
        engine.index.close()
    assert not old_index and inherited==baseline['senses']==62718
    assert coverage==senses.keys() and selected==checks.keys()
    assert pub['headwords']==59182 and pub['senses']==inherited+len(coverage)-len(ALIASES)
    assert pub['examplesComparedInBothFormats']==pub['senses']
    for i in range(0,len(pictures),9):
        group=pictures[i:i+9];sheet=Image.new('RGB',(3*276,((len(group)+2)//3)*368),'#dddddd')
        draw=ImageDraw.Draw(sheet)
        for j,(label,path) in enumerate(group):
            with Image.open(path) as page:
                page.thumbnail((268,340));x=j%3*276+4;y=j//3*368+3
                sheet.paste(page.convert('RGB'),(x,y));draw.text((x,y+341),label,fill='black')
        sheet.save(output/f'sheet-{i//9+1}.png')
    report=dict(registerSha256=sha(REGISTER/'lexicon.json'),intakeSha256=sha(book.work/ARTICLES.name),
                retainedPriorSenses=inherited,retainedPriorHeadwords=baseline['headwords'],newHeadwords=pub['headwords']-baseline['headwords'],
                registerKeys=len(coverage),addedDictionarySenses=pub['senses']-inherited,englishAliases=ALIASES,
                citedExamples=sum(bool(r['examplePassage']) for r in senses.values()),
                composedExamples=sum(not r['examplePassage'] for r in senses.values()),multiwordUntaReadings=protected,
                nativePrintSha256=pub['printedSha256'],pdfSha256=pub['pdfSha256'],selectedProofs=checks)
    (book.work/'Riemann dictionary review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('All previous articles, mathematical senses and examples verified.',flush=True)


def install():
    live=(ROOT/'Saves/Vayrshemon Dictionary').resolve()
    candidate=(STAGE/'publication'/live.name).resolve()
    archive=(ROOT/'Saves/Archive/Previous editions/Before Riemann dictionary senses'/live.name).resolve()
    assert all(p.is_relative_to(ROOT.resolve()) for p in (live,candidate,archive))
    assert candidate.parent==STAGE.resolve()/'publication' and archive.parent.parent.name=='Previous editions'
    proof=json.loads((candidate/'Working/Riemann dictionary review.json').read_bytes())
    assert proof['visualReview'] and proof['registerKeys']==2529
    publication=json.loads((candidate/'Working/publication.json').read_bytes())
    assert publication['examplesComparedInBothFormats']==publication['senses']==65244
    for fmt,n,h in publication['volumeHashes']:
        folder='Letter Print Edition' if fmt=='print' else 'Four-Column Progressive Edition'
        assert sha(candidate/folder/f'Volume {n:02}.vay')==h
    for name,h in [('Vayrshemon Dictionary.vay',proof['nativePrintSha256']),
                   ('Vayrshemon Dictionary - Duplex Print.pdf',proof['pdfSha256'])]:
        assert sha(candidate/'Letter Print Edition'/name)==h
    before=json.loads((STAGE/'baseline.json').read_bytes())
    assert {p.relative_to(live).as_posix():sha(p) for p in live.rglob('*') if p.is_file()}==before
    if archive.exists():raise FileExistsError(archive)
    archive.parent.mkdir(exist_ok=True,parents=True)
    live.rename(archive)
    try:candidate.rename(live)
    except OSError:
        archive.rename(live)
        raise
    print('Published',live,flush=True)


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--install']:install()
    elif not sys.argv[1:]:
        app=QApplication.instance() or QApplication([])
        verify()
    else:raise SystemExit('Verify without arguments, or use --install after visual review.')
