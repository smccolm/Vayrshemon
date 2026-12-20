"""Verify the Milton case revision against the issued ledger and authored words."""
from collections import Counter
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
from pathlib import Path

from tools import paradise_lost_working as p
from tools.editorial_language import TOKEN, WORD

ARCHIVE = p.ROOT/'Saves/Archive/Previous editions/Before Paradise Lost capitalization review'
OLD = ARCHIVE/p.BOOK.name/'Working'
BEFORE = 'faf9329dd4b209ff2e436a742eefc6adc4d2da126bbd41bd9d813c1d11aecba2'
AFTER = '49e2ecd92855924bab719d7694b4b90f9ec2057bf5f9bd9f903005b5b3f1d7b8'


def review(folder):
    assert p.digest(OLD/'ledger.json') == BEFORE
    assert p.digest(folder/'ledger.json') == AFTER
    old = p.read(OLD/'ledger.json')
    new = p.read(folder/'ledger.json')
    assert dict(old, units=new['units']) == new
    assert p.digest(p.SOURCE) == old['sourceSha256']
    for name in ('source-inventory.json', 'unta-readings.json', 'source-validation.json'):
        assert p.digest(OLD/name) == p.digest(folder/name)
    with TemporaryDirectory(dir=p.ROOT/'.local') as scratch:
        assert p.build(Path(scratch)) == new, 'Authored analyses no longer reproduce this publication'
    milestones = []
    for path in sorted((p.WORK/'Milestones').glob('book-*.json')):
        baseline = p.read(path)
        prefix = old['units'][:baseline['units']]
        assert sha256(json.dumps(prefix,sort_keys=True).encode()).hexdigest()==baseline['unitsSha256']
        milestones.append(path.name)
    assert len(milestones)==12
    language,_ = p.load_language()
    language.lexicon.update(p.read(OLD/'dictionary-additions.json')['entries'])
    changes, totals, chapters = [], Counter(), {}
    previous = ''
    for a,b in zip(old['units'],new['units'],strict=True):
        assert dict(a,text=b['text'],gloss=b['gloss']) == b
        assert b['source'].replace('\u2028','\n') == b['originalSource']
        assert a['text']==b['text'] or (previous.endswith(':') and b['text']==language.maxima(a['text']))
        assert len(a['gloss'])==len(b['gloss']) and a['gloss'].lower()==b['gloss'].lower()
        initial = not b['continuesParagraph'] or previous.endswith(('.', '!', '?', ':'))
        tokens = [s for s in TOKEN.findall(b['analysis']) if WORD.fullmatch(s)]
        words = iter(b['text'].split())
        entries = []
        counts = Counter(passages=1,nativeWords=len(b['text'].split()),glossSlots=len(tokens))
        for i,(token,was,now) in enumerate(zip(tokens,a['gloss'].split(' · '),b['gloss'].split(' · '),strict=True)):
            form,_,keys = language.word(token.rstrip(':'))
            word = ' '.join(next(words) for _ in form.split())
            expected = language.maxima(form) if initial else form
            assert word.rstrip('.,!?;:') == expected, (b['id'],i,word,expected)
            counts['properNameComponents'] += sum(language.lexicon[k]['pos']=='proper' for k in keys)
            if initial:
                assert not now[0].islower(), (b['id'],i,now)
                counts['openings'] += 1
            if was!=now:
                entries.append(dict(slot=i+1,before=was,after=now))
                counts['glossChanges'] += 1
            initial = word.endswith(('.', '!', '?', ':'))
        assert next(words,None) is None
        previous = b['text']
        change = dict(unit=b['id'],reference=b['reference'],gloss=entries)
        if a['text']!=b['text']:
            counts['nativeChanges'] += 1
            change['native'] = dict(before=a['text'].split()[0],after=b['text'].split()[0])
        if entries or 'native' in change:
            counts['changedPassages'] += 1
            changes.append(change)
        totals.update(counts)
        chapters.setdefault(b['chapter'],Counter()).update(counts)
    assert totals['passages']==1993 and totals['nativeChanges']==137 and totals['glossChanges']==1792
    return dict(previousLedgerSha256=BEFORE,ledgerSha256=AFTER,previousMilestonesVerified=milestones,
                scope='Chart capitals and matching gloss initials after . ! ? and colon, including across aligned passages. Proper names and named gloss components retain their case.',
                suppliedEnglishUnchanged=True,analysesUnchanged=True,untaUnchanged=True,changesOnlyToCase=True,
                totals=totals,sections=chapters,changes=changes)


def written_changes(work, letter):
    """Produce the offset-preserving display update for installed scores."""
    from Speech.native import open_book
    from Speech.book_player.catalog import map_words, FIRST_EDITION
    from Speech.book_player.written import apply_case
    before = open_book(ARCHIVE/'Paradise Lost - Letter Print Edition'/letter.name)
    after = open_book(letter)
    parallel = open_book(work/(p.BOOK.name+'.vay') if work!=p.WORK else p.BOOK/(p.BOOK.name+'.vay'))
    assert before.sha256==FIRST_EDITION
    assert p.digest(work/'ledger.json')==AFTER and p.digest(OLD/'ledger.json')==BEFORE
    assert p.read(work/'page-index.json')==p.read(OLD/'page-index.json')
    changes = {}
    rows = p.read(work/'ledger.json')['units']
    prior = p.read(OLD/'ledger.json')['units']
    for a,b,unit in zip(prior,rows,parallel.units.values(),strict=True):
        assert (b['text'],b['gloss'],b['source'])==(unit.text,unit.gloss,unit.source)
        key = b['id']
        if key in {'pl.00001.001','pl.00003.001'}:
            continue
        assert a['text']==before.units[key].text and b['text']==after.units[key].text
        change = {}
        for field in ('text','gloss'):
            edits = [[len(a[field])-j,x,y] for j,(x,y) in enumerate(zip(a[field],b[field],strict=True)) if x!=y]
            if edits:
                assert apply_case(a[field],edits)==b[field]
                change['native' if field=='text' else field]=edits
        old = map_words(before.units[key],unit,False,b['kind'])
        new = map_words(after.units[key],unit,False,b['kind'])
        pages = []
        for i,(left,right) in enumerate(zip(old,new,strict=True)):
            assert dict(left,page=right['page'])==right
            if left['page']!=right['page']:
                pages.append([len(new)-i,right['page']])
        if pages:
            change['pages']=pages
        if change:
            changes[key]=change
    return dict(ledger=AFTER,letter=after.sha256,progressive=parallel.sha256,changes=changes)


if __name__ == '__main__':
    result = review(p.WORK)
    print(json.dumps(result['totals']))
