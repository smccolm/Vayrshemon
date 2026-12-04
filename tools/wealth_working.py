"""Build Smith's four-column manuscript from source-anchored native analyses."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
import re
from shutil import copy2

from tools.compose_historical_book import compose
from tools.dampier_working import WORK as DAMPIER, source_language
from tools.leviathan_working import number_gloss
from tools.paradise_lost_working import ROOT, read, write, digest
from tools.shakespeare_endin import check_clean
from tools.shakespeare_lexicon import lexical_entries
from tools.unta_language import quantity, semantic_key
from tools.wealth_tables import compile_tables
from tools.wealth_headings import heading_analyses
from vayrshemon.archive_language import base


TITLE = 'The Wealth of Nations'
EDITION = ROOT/'Saves'/(TITLE+' - Four-Column Progressive Edition')
WORK = EDITION/'Working'
SOURCE = ROOT/'Inputs/Sources'/'Adam Smith - The Wealth of Nations (1776, combined).html'


def inventory(data):
    rows = {}
    def put(key, text, section):
        assert key not in rows
        rows[key] = (text, section)
    put('title', data['title'], 'Title page')
    for i, line in enumerate(data['frontispiece'],1):
        put('front'+str(i),line,'Frontispiece')
    put('contents','Contents','Contents')
    for i, entry in enumerate(data['contents'],1):
        put(f'contents{i:02}',entry['text'],'Contents')
    marks={b['id'][5:]:b['mark'] for b in data['blocks'] if b['kind']=='note'}
    def body(b, section):
        if b['kind']=='note':
            for item in b['blocks']:
                body(item,section)
        elif b['kind']=='table':
            for i,cells in enumerate(b['rows'],1):
                put(f"{b['id']}.r{i:03}", ' | '.join(c['value'] for c in cells),section)
        else:
            text = re.sub(r'⟦([0-9-]+)⟧',lambda m:marks[m[1]],b['text'])
            put(b['id'],text,section)
    for b in data['blocks']:
        section = 'Introduction and Plan of the Work' if not b['book'] else f"Book {b['book']}" + (f" · chapter {b['chapter']}" if b['chapter'] else '')
        body(b,section)
    return rows


def match_specialist_proofs(stage):
    """Compare the current notes and tables to the material that was actually typeset."""
    for kind in ('table','footnote'):
        receipt=WORK/(kind+'-layout-review.json')
        if not receipt.exists():
            continue
        report=read(receipt)
        proof=Path(report['proofDirectory'])
        name=kind+'-translations.json'
        if not (proof/name).exists():
            continue
        old=read(proof/name)
        current=read(stage/name)
        old.pop('sourceSha256')
        source=current.pop('sourceSha256')
        identical=old==current
        if kind=='table':
            identical=identical and read(proof/'table-numerals.json')==read(stage/'table-numerals.json')
        else:
            note_tables={key for n in current['notes'] for key in n['blocks']}
            def embedded(where):
                return [t for t in read(where/'table-translations.json')['tables'] if t['sourceId'] in note_tables]
            identical=identical and embedded(proof)==embedded(stage)
        if identical:
            report['identicalMaterialInSourceSha256']=source
        else:
            report.pop('identicalMaterialInSourceSha256',None)
        write(stage/receipt.name,report)


def compose_with_contents(stage, name, reuse):
    from vayrshemon.page_numbering import digits

    ledger = read(stage/'ledger.json')
    contents = read(WORK/'english-structure.json')['contents']
    by_id = {u['sourceId']: u for u in ledger['units']}
    entries = []
    for i, entry in enumerate(contents, 1):
        key = f'contents{i:02}'
        if entry['target'] in by_id:
            entries.append((by_id[key], entry['target']))
    # Section headings use the first unit of their opening paragraph. Long
    # contents titles receive their reference after their last aligned clause.
    openings = {target: 'smith.'+target+'.001' for _, target in entries}
    def positions(spreads):
        page_for = {uid: s['leftPage'] for s in spreads for uid in s['unitIds']}
        return {target: page_for[uid] for target, uid in openings.items()}

    receipt = WORK/'contents-folios.json'
    pages = read(receipt)['openings'] if reuse and receipt.exists() else {}
    cache = {'directory': ROOT/'.local'/'wealth-1776'/'layout-cache'}
    def measure(preflight):
        for unit, target in entries:
            if target in pages:
                page = pages[target]
                number = quantity(page, notation='digits')['form']
                assert number == digits(page)
                unit['contentsFolioText'] = dict(text=' · '+number, gloss=' · '+str(page), source=' · '+str(page))
        write(stage/'ledger.json',ledger)
        return compose(stage/'ledger.json',stage/'snapshot.json',stage/name,
                       reuse=reuse if 'signature' not in cache else None, pass_cache=cache, preflight=preflight)
    for _ in range(6):
        measured = positions(measure(True)['index'])
        if measured == pages:
            break
        pages = measured
    else:
        raise ValueError('Contents folios did not settle against the measured headings.')
    snapshot = read(stage/'snapshot.json')
    snapshot['head'] = 'smith-'+digest(stage/'ledger.json')
    write(stage/'snapshot.json',snapshot)
    report = measure(False)
    assert positions(read(stage/'page-index.json')['spreads']) == pages
    write(stage/receipt.name,dict(sourceSha256=ledger['sourceSha256'],nativeSha256=report['sha256'],
          contentsEntries=len(contents),openingSpreadsVerified=len(pages),openings=pages))
    return report


def build(stage, tables_only=False, notes_only=False):
    data = read(WORK/'english-structure.json')
    note_for={}
    for note in (b for b in data['blocks'] if b['kind']=='note'):
        for i,child in enumerate(note['blocks']):
            keys=([f"{child['id']}.r{n:03}" for n in range(1,len(child['rows'])+1)]
                  if child['kind']=='table' else [child['id']])
            for key in keys:
                note_for[key]=(note['id'],note['mark'],i==0 and key==keys[0])
    source_hash = digest(SOURCE)
    assert source_hash==read(WORK/'source-review.json')['sourceSha256']
    rows=inventory(data)
    lang,_,_=source_language()
    vocab=read(WORK/'vocabulary.json')
    additions,labels=lexical_entries(lang,vocab['names'],vocab['senses'],vocab['places'])
    assert additions.keys().isdisjoint(lang.lexicon)
    lang.lexicon.update(additions)
    lang.glosses.update(labels)
    for key,label in vocab.get('labels',{}).items():
        assert key in lang.lexicon
        lang.glosses[key]=label
    units=[]
    offsets=Counter()
    sequence=Counter()
    ranks={k:i for i,k in enumerate(rows)}
    readings=[]
    table_readings=[]
    def numerals(analysis,uid,column=None):
        def number(m):
            value=int(m[2])
            denominator=int(m[3] or 1)
            kind='fraction' if m[3] else 'ordinal' if m[4] else 'cardinal'
            notation='digits' if m[1]=='#' else 'words'
            q=quantity(value,kind,denominator,notation=notation)
            k=semantic_key(value,kind,denominator,notation=notation)
            if k not in lang.lexicon:
                additions[k]=lang.lexicon[k]=dict(form=q['form'],roman=lang.reading(q['spokenForm']),
                    pos='numeral',meaning=f'Unta {kind} {Fraction(value,denominator)}',origin='Unta chart 2')
            assert lang.lexicon[k]['form']==q['form']
            lang.glosses[k]=str(Fraction(value,denominator)) if kind=='fraction' else number_gloss(value,kind=='ordinal',notation)
            entry=dict(unit=uid,key=k,value=value,denominator=denominator,kind=kind,notation=notation)
            if column is not None:
                table_readings.append(dict(entry,column=column))
            else:
                readings.append(entry)
            return k
        return re.sub(r'([@#])(\d+)(?:/(\d+))?(o?)',number,analysis)
    tables=compile_tables(data['blocks'],read(WORK/'table-labels.json'),lang,numerals)
    write(stage/'table-translations.json',dict(sourceSha256=source_hash,tables=tables,
          layout="Vertical rules separate cells. Parentheses repeat a value from a cell spanning more than one source row."))
    write(stage/'table-numerals.json',table_readings)
    paths=[] if notes_only or tables_only else sorted((WORK/'Analyses').glob('*.txt'))
    if not tables_only:
        paths+=sorted((WORK/'Footnotes').glob('*.txt'))
    for path in paths:
        for line in path.read_text(encoding='utf8').splitlines():
            if not line.strip():
                continue
            key,end_words,analysis=line.split(' | ')
            text,section=rows[key]
            begin=offsets[key]
            if begin>=len(text):
                raise ValueError('Repeated completed source block '+key)
            if end_words=='$':
                end=len(text)
            else:
                match=text.find(end_words,begin)
                if match<0:
                    raise ValueError(f'{path.name} {key} after character {begin}: missing anchor {end_words!r}')
                end=match+len(end_words)
            assert end==len(text) or text[end].isspace(), (key,end_words)
            sequence[key]+=1
            uid=f"smith.{key}.{sequence[key]:03}"
            analysis=numerals(analysis,uid)
            try:
                lang.compile(analysis)
            except ValueError as error:
                raise ValueError(f'{path.name} {uid}: {error}') from error
            excerpt=text[begin:end]
            if key=='front1' and end==len(text) and not begin:
                excerpt=excerpt.replace(' into ', '\u2028into ').replace(' of the Wealth','\u2028of the Wealth')
            units.append(dict(id=uid,chapter=section,reference=section+' · '+key,sourceId=key,sourceOffsets=[begin,end],
                              source=excerpt,analysis=analysis,continuesParagraph=bool(begin)))
            offsets[key]=end
            while offsets[key]<len(text) and text[offsets[key]].isspace():
                offsets[key]+=1
    if not (notes_only or tables_only):
        derived=heading_analyses(data,WORK/'Analyses'/'02-contents.txt',read(WORK/'heading-variants.json'))
        active_end=max(ranks[u['sourceId']] for u in units if u['sourceId'] not in note_for)
        all_headings=[]
        for key,analysis in derived.items():
            title,section=rows[key]
            uid='smith.'+key+'.001'
            at=len(readings)
            analysis=numerals(analysis,uid)
            native=lang.compile(analysis)
            heading=dict(id=uid,chapter=section,reference=section+' · '+key,sourceId=key,
                         sourceOffsets=[0,len(title)],source=title,analysis=analysis,continuesParagraph=False)
            all_headings.append(dict(heading,**native))
            if ranks[key]<=active_end and not offsets[key]:
                units.append(heading)
                offsets[key]=len(title)
            else:
                del readings[at:]
        write(stage/'heading-translations.json',dict(sourceSha256=source_hash,headings=all_headings))
    units.sort(key=lambda u:(ranks[u['sourceId']], u['sourceOffsets'][0]))
    compiled=lang.compile_units(units)
    for unit in compiled:
        source_marks=Counter(re.findall(r'[*†‡]',unit['source']))
        for field in ('text','gloss'):
            assert Counter(re.findall(r'[*†‡]',unit[field]))==source_marks,('Footnote reference',unit['id'],field)
    last_body=max((ranks[u['sourceId']] for u in compiled if u['sourceId'] not in note_for),default=-1)
    if not tables_only:
        note_units=[u for u in compiled if u['sourceId'] in note_for]
        for u in note_units:
            note_id,mark,first=note_for[u['sourceId']]
            u['footnote']=note_id
            if first and not u['sourceOffsets'][0]:
                u['hierarchyPrefix']=mark+' '
        notes=[dict(id=n['id'],mark=n['mark'],page=n['page'],blocks=[b['id'] for b in n['blocks']])
               for n in data['blocks'] if n['kind']=='note']
        assert {n['id'] for n in notes}=={u['footnote'] for u in note_units}
        prose_keys={child['id'] for n in data['blocks'] if n['kind']=='note'
                   for child in n['blocks'] if child['kind']!='table'}
        assert prose_keys=={u['sourceId'] for u in note_units}
        for key in prose_keys:
            assert offsets[key]==len(rows[key][0]),('Partial footnote',key)
        write(stage/'footnote-translations.json',dict(sourceSha256=source_hash,notes=notes,units=note_units))
        if not notes_only:
            compiled=[u for u in compiled if ranks[u['sourceId']]<=last_body]
            for key in list(offsets):
                if ranks[key]>last_body:
                    del offsets[key]
            present={u['id'] for u in compiled}
            readings[:]=[r for r in readings if r['unit'] in present]
    table_ids=set()
    if tables_only:
        compiled=[]
        offsets.clear()
        readings.clear()
    for table in tables:
        for row in table['rows']:
            key=row['id']
            if notes_only and key not in note_for:
                continue
            if not (tables_only or notes_only) and ranks[key]>last_body:
                continue
            raw,section=rows[key]
            uid='smith.'+key
            table_ids.add(uid)
            unit=dict(id=uid,sourceId=key,sourceOffsets=[0,len(raw)],sourceWordCount=sum(w!='|' for w in raw.split()),
                      chapter=section,reference=f"Table {table['id']}, row {row['row']}",tableId=table['id'],
                      source=row['source'],analysis=row['analysis'],text=row['text'],gloss=row['gloss'],keys=row['keys'])
            if key in note_for:
                unit['footnote']=note_for[key][0]
            compiled.append(unit)
            offsets[key]=len(raw)
    readings.extend(n for n in table_readings if n['unit'] in table_ids)
    compiled.sort(key=lambda u:(ranks[u['sourceId']],u['sourceOffsets'][0]))
    if not (notes_only or tables_only):
        for key,(text,_) in rows.items():
            if ranks[key]<last_body:
                assert offsets[key]==len(text),('Untranslated passage before the manuscript endpoint',key)
    for u in compiled:
        check_clean(u,lang)
    complete=all(offsets[k]==len(t) for k,(t,_) in rows.items())
    coverage={k:offsets[k] for k in rows if offsets[k]}
    section_counts={}
    for key,(text,section) in rows.items():
        count=section_counts.setdefault(section,dict(blocks=0,finished=0,sourceWords=0,translatedWords=0))
        count['blocks']+=1
        count['finished']+=int(offsets[key]==len(text))
        count['sourceWords']+=sum(w!='|' for w in text.split())
        count['translatedWords']+=sum(w!='|' for w in text[:offsets[key]].split())
    ledger=dict(book=TITLE,editionLabel='Four-column progressive edition'+('' if complete else ' · in progress'),
                languageVersion='0.14',status='complete' if complete else 'incomplete',sourceLabel='Adam Smith · English · 1776',wrapLongWords=True,
                sourceSha256=source_hash,sourceWords=sum(sum(w!='|' for w in t.split()) for t,_ in rows.values()),
                translatedSourceWords=sum(s['translatedWords'] for s in section_counts.values()),units=compiled)
    write(stage/'ledger.json',ledger)
    write(stage/'coverage.json',dict(sourceBlocks=len(rows),finishedSourceBlocks=sum(offsets[k]==len(t) for k,(t,_) in rows.items()),
          sourceEndOffsets=coverage,partialSourceBlocks=[k for k,n in coverage.items() if n<len(rows[k][0])],
          sections=section_counts,status=ledger['status']))
    write(stage/'unta-readings.json',readings)
    write(stage/'dictionary-additions.json',additions)
    parent=read(DAMPIER/'snapshot.json')
    snap=deepcopy(parent['snapshot']['language'])
    sid='smith.wealth.source'
    snap['sources'].append(dict(base(sid,TITLE,None,'',status='draft'),kind='other',
                               path=SOURCE.relative_to(ROOT).as_posix(),sha256=source_hash))
    prior={(e['label'],e['headword'],sense['definition']) for e in snap['lexicon'] for sense in e['senses']}
    for key in sorted({k for u in compiled for k in u['keys']}):
        e=lang.lexicon[key]
        if (key,e['form'],e['meaning']) in prior:
            continue
        eid='smith.lex.'+key
        snap['lexicon'].append(dict(base(eid,key,sid,e['origin'],status='draft'),headword=e['form'],orthographyId='thimfora-79',
            pronunciation=e['roman'],ipa='',partOfSpeech=e['pos'],senses=[dict(id=eid+'.sense',definition=e['meaning'],status='draft',
            citations=[dict(sourceId=sid,locator=key)])],variants=[],etymology=e['origin'],exampleIds=[],audioLinks=[]))
    write(stage/'snapshot.json',dict(head='smith-'+digest(stage/'ledger.json'),snapshot=dict(language=snap)))
    return ledger


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--check',action='store_true')
    proofs=cli.add_mutually_exclusive_group()
    proofs.add_argument('--proof-tables',action='store_true')
    proofs.add_argument('--proof-notes',action='store_true')
    args=cli.parse_args()
    if args.proof_tables or args.proof_notes:
        kind='table' if args.proof_tables else 'footnote'
        stage=Path(mkdtemp(prefix=kind+'s-',dir=ROOT/'.local'/'wealth-1776'))
        ledger=build(stage,tables_only=args.proof_tables,notes_only=args.proof_notes)
        report=compose(stage/'ledger.json',stage/'snapshot.json',stage/(kind.title()+'s.vay'),
                       pass_cache={'directory':ROOT/'.local'/'wealth-1776'/'layout-cache'})
        for name in ('table-translations.json','table-numerals.json') if args.proof_tables else ('footnote-translations.json',):
            copy2(stage/name,WORK/name)
        write(WORK/(kind+'-layout-review.json'),dict(sourceSha256=ledger['sourceSha256'],
              translationsSha256=digest(WORK/(kind+'-translations.json')),units=report['units'],
              pages=report['pages'],allFourColumnsMatchLedger=report['allFourColumnsMatchLedger'],
              saveReopenIdentical=report['saveReopenIdentical'],missingGlyphs=report['missingGlyphs'],
              verticalOverset=report['verticalOverset'],numerals=len(read(stage/'unta-readings.json')),
              proofDirectory=str(stage)))
        print(report['pages'],'verified',kind,'proof pages',flush=True)
        return
    with TemporaryDirectory(dir=WORK) as tmp:
        stage=Path(tmp)
        ledger=build(stage)
        print(f"{ledger['translatedSourceWords']}/{ledger['sourceWords']} source words, {len(ledger['units'])} aligned passages",flush=True)
        if args.check:
            return
        name = TITLE + (' - Four-Column Progressive Edition.vay' if ledger['status']=='complete' else ' - Translation in Progress.vay')
        target=EDITION/name
        reuse=target if target.is_file() else None
        prior_hash=digest(target) if reuse else None
        if not reuse and ledger['status']=='complete':
            checkpoint=EDITION/(TITLE+' - Translation in Progress.vay')
            if checkpoint.is_file():
                reuse=checkpoint
        if reuse and digest(reuse)!=read(WORK/'layout-validation.json')['sha256']:
            raise ValueError('The saved book has edits. Reconcile them before replacing it.')
        if reuse:
            old=read(WORK/'coverage.json')['sourceEndOffsets']
            next_coverage=read(stage/'coverage.json')
            new=next_coverage['sourceEndOffsets']
            partial=set(next_coverage['partialSourceBlocks'])
            revised_source=read(WORK/'ledger.json')['sourceSha256']!=ledger['sourceSha256']
            for key, previous_end in old.items():
                # A scan correction can shorten a fully translated block, e.g. Caesar to Cæsar.
                if key not in new or (new[key]<previous_end and (not revised_source or key in partial)):
                    raise ValueError(f'Translation coverage regressed in {key}')
        if reuse and not read(WORK/'ledger.json').get('wrapLongWords'):
            reuse=None
        report=compose_with_contents(stage,name,reuse)
        match_specialist_proofs(stage)
        if (digest(target) if target.is_file() else None)!=prior_hash:
            raise ValueError('The saved book changed during composition. Reconcile it before replacing it.')
        for p in stage.iterdir():
            if p.is_dir():
                dest=WORK/p.name
                dest.mkdir(exist_ok=True)
                for child in p.iterdir():
                    copy2(child,dest/child.name)
            else:
                p.replace(target if p.name==name else WORK/p.name)
        print(f"{report['pages']} verified native pages at {target}",flush=True)


if __name__=='__main__':
    main()
