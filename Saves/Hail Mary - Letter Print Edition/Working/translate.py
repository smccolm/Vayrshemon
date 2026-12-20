"""Private prayer edition. Run with the repository root on PYTHONPATH."""
import json, sqlite3
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
from tools import translation_policy as policy
from tools.compose_historical_book import compose, texts
from vayrshemon import forge, language
from vayrshemon.archive_language import base
from vayrshemon.native_storage import unpack
from tools import shakespeare_project as sh
from tools.editorial_language import load_current
from tools.shakespeare_project import SEALED_BIBLE as witness, ROOT
lang,pin=load_current()
sh.inherit_reviewed_bible_vocabulary(lang.lexicon,witness)
sh.inherit_reviewed_bible_names(lang.lexicon,lang.glosses,witness)
sh.inherit_sealed_reading_slots(lang.roman,witness)
names, labels=sh.sealed_name_readings(ROOT/witness['package'],witness['manifestSha256'],witness['forgeHead'])
for k,(name,label) in names.items():
    assert lang.lexicon[k]['semanticId']==name['semanticId']
    lang.lexicon[k].update(form=name['after'],roman=name['afterRoman'],nameWitness=witness['version'])
    lang.glosses[k]=label
lang.glosses.update(labels)

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PROOF = HERE/'Four-column'
MANUSCRIPT = PROOF/'Hail Mary - Four-Column Progressive Edition.vay'
TEXT = HERE/'Hail Mary - English.txt'
LEDGER = HERE/'ledger.json'
TITLE = 'Hail Mary'
rows = [
 ('Hail, Mary, full of grace,','greeting:excl, kjv_mary_jesus, full of grace,', True),
 ('the Lord is with thee.','lord with thou be:pr.', False),
 ('Blessed art thou among women,','thou among woman:pl bless:psv:adj be:pr,', True),
 ('and blessed is the fruit of thy womb, Jesus.','and fruit of thy/womb, kjv_jesus_matthew, bless:psv:adj be:pr.', False),
 ('Holy Mary, Mother of God,','holy kjv_mary_jesus, mother of god,', True),
 ('pray for us sinners, now and at the hour of our death.','for wepl sin:ag:pl pray:imp, now and at hour of ourpl/death.', False),
 ('Amen.', 'amen.', True),
]
note = ('The traditional English Catholic prayer. Luke 1:28 supplies the greeting and the singular familiar address. '
        'John 1:14 supplies the exact phrase for full of grace. Both blessings retain the predicate of Luke 1:42. '
        'Yeshūa stands in apposition to the fruit of the womb. The petition uses the imperative of 1 Thessalonians 5:25. '
        'The sinners are the people praying, each with a mortal hour. Plural we and its possessive refer to the same people. '
        'The final optative means So may it be. No new roots or change to the historical Bible.')
units = []
source = '\n'.join(row[0] for row in rows)+'\n'
p = 0
for n,(line,analysis,initial) in enumerate(rows,1):
    u = dict(id=f'mari.{n}',chapter=1,reference=f'Hail Mary {n}',start=p,end=p+len(line),
             source=policy.display(line),analysis=analysis,initial=initial,**lang.compile(analysis,initial))
    u['transliteration']=u['text']
    p = u['end']+1
    assert line==source[u['start']:u['end']]==u['source']
    units.append(u)
def validate(units):
    names = {k:dict(lang.lexicon[k],label=label) for k,label in
             [('kjv_mary_jesus','Mary'),('kjv_jesus_matthew','Jesus')]}
    assert dict(policy.validate_edition(units,names))==dict(kjv_mary_jesus=2,kjv_jesus_matthew=1)
    for u in units:
        assert u['text']==u['transliteration']==lang.compile(u['analysis'],u['initial'])['text']
        assert u['source']==source[u['start']:u['end']]
    assert '\n'.join(u['source'] for u in units)+'\n'==source
    assert units[5]['keys'].count('wepl')==2 and units[5]['keys'].count('wesg')==0
    assert units[2]['text'].split()[-2:][0]==units[3]['text'].split()[-2:][0]
validate(units)

def witness_checks():
    path = ROOT/'Saves/KJV Bible v0.10-kjv.285/complete-translation-ledger.json'
    verses={u['reference']:u['text'] for u in sh.read(path)['units']}
    comparisons = {
        'Luke 1:28':['greeting:excl','lord with thou be:pr','thou among woman:pl bless:psv:adj be:pr'],
        'Luke 1:30':['kjv_mary_jesus','god'], 'Luke 1:31':['kjv_jesus_matthew','thy/womb'],
        'Luke 1:35':['holy','of god'],'Luke 1:42':['thou among woman:pl bless:psv:adj be:pr and fruit of thy/womb bless:psv:adj be:pr'],
        'Luke 1:43':['mother of'],'John 1:14':['full of grace'], '1 Thessalonians 5:25':['pray:imp'],
        'Matthew 6:13':['amen.']}
    for ref, tests in comparisons.items():
        for a in tests:
            assert lang.compile(a,initial=a=='amen.')['text'] in verses[ref],(ref,a)
    return dict(path=str(path.relative_to(ROOT)),sha256=sh.sha(path),clauses=comparisons)

def branch():
    # Same compact import practice as KJV 285. Keep the full ancestry read-only.
    project=HERE/'Hail Mary.vayforge'
    src=ROOT/pin['forgeProject']
    with sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True) as db:
        record=json.loads(db.execute('SELECT body FROM commits WHERE id=?',(pin['forgeHead'],)).fetchone()[0])
    assert forge.digest(record)==pin['forgeHead']
    snapshot=record['snapshot']
    fp=forge.ForgeProject(project) if project.exists() else forge.ForgeProject.create(project,TITLE,snapshot)
    status=fp.status()
    imported=next(r['head'] for r in status['branches'] if r['name']=='main')
    assert fp.read(imported)['snapshot']==snapshot
    if status['branch']=='main':
        status=fp.branch('hail-mary',status['generation'],version=imported)
    assert status['branch']=='hail-mary' and not status['dirty']
    data=snapshot['language']
    sid='mari.source'
    data['sources'].append(dict(base(sid,TITLE,None,''),kind='other',path=TEXT.relative_to(ROOT).as_posix(),sha256=sh.sha(TEXT)))
    for key in ('kjv_mary_jesus','kjv_jesus_matthew'):
        e=lang.lexicon[key]
        data['lexicon'].append(dict(base('mari.'+key,key,sid,'Luke 1:30–31','draft',e['meaning']),
            headword=e['form'],orthographyId='thimfora-79',pronunciation=e['roman'],ipa='',partOfSpeech='proper',
            exampleIds=[],variants=[],etymology='Inherited from KJV 285',audioLinks=[],
            senses=[dict(id='mari.sense.'+key,definition=e['meaning'],status='draft',citations=[dict(sourceId=sid,locator=key)])]))
    snapshot['tests'].append(dict(id='mari.prayer',title=TITLE,ruleIds=[],paragraphs=[
        dict(text=u['text'],translation=u['source'],analysis=u['analysis']+'\n'+u['gloss']) for u in units]))
    snapshot['wiki'].append(dict(id='mari.reading',title=TITLE,ruleIds=[],body=note))
    snapshot['decisions'].append(dict(id='mari.number',status='draft',choice='wepl and ourpl',evidence=note))
    if status['head']==imported:
        status=fp.replace_draft(snapshot,status['generation'])
        status=fp.commit('Hail Mary · Prayer in Vayrshemon',status['generation'])
    assert fp.read(status['head'])['snapshot']==snapshot
    sh.write(HERE/'forge-reference.json',dict(parentProject=pin['forgeProject'],originalHead=pin['forgeHead'],
        localImportHead=imported,importedSnapshotSha256=forge.digest(fp.read(imported)['snapshot']),
        head=status['head'],branch=status['branch']))
    needed=set(k for u in units for k in u['keys'])
    linked={x for r in data['morphology'] for x in r['entryIds']}
    linked.update(x for c in data['corpus'] for t in c['tokens'] for x in t['entryIds'])
    data['lexicon']=[e for e in data['lexicon'] if e['label'] in needed or e['id'] in linked]
    language.validate_data(data)
    return dict(head=status['head'],snapshot=dict(language=data))

def proof():
    text=TEXT.read_bytes() if TEXT.exists() else source.encode()
    assert text==source.encode()
    if not TEXT.exists(): TEXT.write_bytes(text)
    material=dict(book=TITLE,languageVersion='0.13 with KJV 285 names',editionLabel='Four-column progressive edition',
        sourceLabel='Traditional English prayer',status='complete',sourceSha256=sh.sha(TEXT),parent=pin,
        decisions=note,bible=witness_checks(),units=units,lexicon={k:lang.lexicon[k] for k in sorted({k for u in units for k in u['keys']})})
    if LEDGER.exists(): assert sh.read(LEDGER)==material
    else: sh.write(LEDGER,material)
    snapshot=branch()
    if not MANUSCRIPT.exists():
        with TemporaryDirectory(dir=HERE) as tmp:
            path=Path(tmp)/'snapshot.json'
            sh.write(path,snapshot)
            compose(LEDGER,path,MANUSCRIPT)
    saved=unpack(sh.read(MANUSCRIPT))['state']
    checked=deepcopy(units)
    for i in range(4):
        arr=[v for page in saved['pages'][i//2::2] for v in texts(sorted(page['frames'],key=lambda f:int(f['x']))[i%2])]
        for u,v in zip(checked,arr,strict=True): u[('text','transliteration','gloss','source')[i]]=v
    assert checked==units
    validate(checked)
    print('Verified all four columns.',len(saved['pages']),flush=True)

if __name__=='__main__':
    proof()
