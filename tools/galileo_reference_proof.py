"""Compare the three Galileo reference editions with their preceding publications."""
import argparse
import json

from tools.conventional_reference import edition, reference_nodes, write_json
from tools.dictionary_corpus import sha
from tools.dictionary_lexicon import load_gzip
from tools.galileo_reference import ATTESTATIONS, GROUPS, INTAKE, QUOTATIONS, entries, table
from tools.galileo_source import ROOT, WORK

ARCHIVE=ROOT/'Saves/Archive/Previous editions/Before Galileo reference entries'
REPORT='Galileo publication review.json'


def read(path):
    return json.loads(path.read_bytes())


def previous(name):
    archived=ARCHIVE/name
    return archived if archived.is_dir() else ROOT/'Saves'/name


def articles(folder):
    result={}
    for file in sorted((folder/'Index data').glob('articles-*.js')):
        volume=json.loads(file.read_text('utf8').partition('=')[2].removesuffix(';'))
        assert not result.keys() & volume.keys()
        result.update(volume)
    return result


def check_book(kind):
    book=edition(kind)
    root=book.work.parent
    old=previous(book.title)
    assert root.resolve()!=old.resolve()
    before=read(old/'Working/publication.json')
    after=read(book.work/'publication.json')
    baseline, current=articles(old),articles(root)
    nodes=reference_nodes(kind)
    intake=load_gzip(edition('dictionary').work/INTAKE)
    assert intake['entries'].keys()==entries().keys()
    assert intake['ledgerSha256']==sha(WORK/'ledger.json.gz')
    source_manuscript,=WORK.parent.glob('*.vay')
    source_hash=read(WORK/'Editorial review/passage-comparison-summary.json')['releasedNativeSha256']
    assert sha(source_manuscript)==source_hash
    pdf=book.folders['print']/(book.title+' - Duplex Print.pdf')
    assert after['pdfSha256']==sha(pdf)
    assert after['printedSha256']==sha(book.folders['print']/(book.title+'.vay'))
    if kind=='dictionary':
        found={}
        inherited=0
        for n in nodes:
            word=str(n['id'])
            old_rows=baseline.get(word,[])
            rows=current[word]
            assert len(rows)==len(n['reads'])>=len(old_rows)
            for j,s in enumerate(n['reads']):
                key=s['id'].removeprefix('galileo-') if s['id'].startswith('galileo-') else None
                w=s.get('galileoWitness')
                if w:
                    key,=w['registerKeys']
                    assert ATTESTATIONS[key]==s['id']
                if j<len(old_rows):
                    inherited+=1
                    expected=old_rows[j].copy()
                    if w:
                        expected[1]+=' '+w['example']
                        expected[3]+=' '+w['exampleEnglish']+' '+' '.join(w['references'])
                    assert rows[j]==expected,(word,j)
                if key:
                    assert key not in found
                    r=intake['entries'][key]
                    assert w or rows[j][:4]==[r[k] for k in ('definition','example','meaning','exampleEnglish')]
                    found[key]=dict(word=n['id'],sense=j+1,example=r['examplePassage'],
                                    decision='additional attestation' if w else 'sense')
        assert set(found)==set(intake['entries'])-QUOTATIONS
        assert inherited==before['senses'] and baseline.keys()<=current.keys()
        assert after['senses']==before['senses']+len(found)-len(ATTESTATIONS)
        details=dict(assessedKeys=len(intake['entries']),sourceOnlyQuotations=sorted(QUOTATIONS),
                     addedHeadwords=after['headwords']-before['headwords'],addedSenses=after['senses']-before['senses'],
                     inheritedSensesVerified=inherited,additionalWitnesses=len(ATTESTATIONS),intake=found)
    else:
        old_groups=read(old/'Working/sense-groups.json')
        groups=read(book.work/'sense-groups.json')
        assert groups[:len(old_groups)]==old_groups
        for k,r in baseline.items():assert current[k]==r,k
        new=groups[len(old_groups):]
        records={s['id']:s for n in nodes for s in n['reads']}
        for row,(label,_,keys) in zip(new,table(GROUPS),strict=True):
            assert row['title']==label
            assert [m['sense'] for m in row['members']]==['galileo-'+k for k in keys.split()]
            for m,article in zip(row['members'],current[str(row['number'])],strict=True):
                sense=records[m['sense']]
                assert article[0]==m['word'] and article[2]==sense['example'] and article[4]==sense['exampleEnglish']
        details=dict(inheritedGroupsVerified=len(old_groups),addedGroups=len(new),
                     illustratedReadings=sum(len(f['members']) for f in new),
                     distinctGalileoHeadwords=len({m['word'] for f in new for m in f['members']}),
                     groups=new)
    assert after['examplesComparedInBothFormats']==(after['senses'] or after['groupExamples'])
    details.update(galileoManuscriptSha256=source_hash,galileoLedgerSha256=intake['ledgerSha256'],
                   printSha256=after['printedSha256'],pdfSha256=after['pdfSha256'],
                   progressiveVolumes=after['progressiveVolumes'],progressivePages=after['progressivePages'],
                   nativePrintPages=after['nativePrintPages'],pdfPages=after['pdfPages'])
    write_json(book.work/REPORT,details)
    print(book.title,{k:v for k,v in details.items() if k not in ('intake','groups','sourceOnlyQuotations')})


def check_idioms():
    from tools import vayrshemon_idioms as idioms, idiom_print
    from tools.shakespeare_collected import unpack
    old=previous(idioms.TITLE)
    before=read(old/'Working/entries.json')
    current=read(idioms.WORK/'entries.json')
    prior={r['id']:r for r in before}
    remove_folio=lambda r:{k:v for k,v in r.items() if k!='leftPage'}
    assert [remove_folio(r) for r in current if r['id'] in prior]==[remove_folio(r) for r in before]
    new=[r for r in current if r['id'] not in prior]
    assert {r['id'] for r in new}=={'idiom-842','idiom-843','idiom-844'}
    progressive=read(idioms.WORK/'publication.json')
    printed=read(idiom_print.DEST/idiom_print.MANIFEST)
    assert progressive['nativeReopenVerified'] and printed['nativeReopenIdentical']
    assert progressive['sha256']==printed['sourceSha256']==sha(idioms.FOLDER/(idioms.TITLE+'.vay'))
    assert sha(idiom_print.DEST/idiom_print.NATIVE)==printed['nativeSha256']
    assert sha(idiom_print.DEST/idiom_print.PDF)==printed['pdfSha256'] and printed['pdfTextAndGeometryVerified']
    assert printed['linkedSubjectDestinationsVerified']==len(progressive['subjects'])
    state=unpack(read(idiom_print.DEST/idiom_print.NATIVE))['state']
    pages={p['pageId']:i+2 for i,p in enumerate(state['pages'])}
    physical={r['id']:pages[r['fragments'][0]['pageId']] for r in state['printEdition']['verses']}
    units={u['id']:u for u in load_gzip(WORK/'ledger.json.gz')['units']}
    details=[]
    for r in new:
        w=r['witness']
        u=units[w['key']]
        assert w['nativePassage']==u['text']==r['examples'][0]['native']
        assert w['sourcePassage']==u['source']==r['examples'][0]['english']
        assert w['phrase'] in u['analysis']
        details.append(dict(expression=r['label'],passage=w['key'],subject=r['section'],
                            progressivePage=r['leftPage'],physicalPage=physical[r['id']]))
    report=dict(previousIdiomsVerified=len(before),entries=len(current),examples=printed['examples'],new=details,
                progressivePages=progressive['pages'],nativePrintPages=printed['nativePages'],pdfPages=printed['physicalPages'],
                progressiveSha256=progressive['sha256'],printSha256=printed['nativeSha256'],pdfSha256=printed['pdfSha256'])
    write_json(idioms.WORK/REPORT,report)
    print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('book',choices=('dictionary','thesaurus','idioms'))
    book=parser.parse_args().book
    check_idioms() if book=='idioms' else check_book(book)
