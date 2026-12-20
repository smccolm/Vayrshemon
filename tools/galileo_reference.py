"""Prepare cited dictionary articles and selected Galileo word-choice groups."""
import argparse
import json
import re

from tools.astronomical_register import PACKAGE
from tools.dictionary_corpus import normalize, sha
from tools.dictionary_lexicon import load_gzip, save_gzip
from tools.galileo_source import ROOT, WORK

STAGE = ROOT / '.local/galileo-reference-release'
INTAKE = 'galileo-senses.json.gz'
TABLE = ROOT / 'tools/galileo_reference_readings.txt'
GROUPS = ROOT / 'tools/galileo_reference_groups.txt'
# These strings are reproduced as the objects of a translator's gloss. The
# native construction in the cited passage supplies their interpretation.
QUOTATIONS = {'gal_review_'+k for k in (
    'contentare contestare corum_ventum crepusculum funi_del_cielo giu incitata_movetur '
    'neroungna parete_commune pessum_eat quod_est restino_indietro sursum tantum_abest '
    'tempestata tempestata_si_muove tempestato vadia_monte ventum_libanotum vertigine'
).split()}


def entries():
    return json.loads((PACKAGE/'lexicon.json').read_bytes())['entries']


def language():
    from tools.galileo_working import Reading
    reader = Reading()
    used = load_gzip(WORK/'used-vocabulary.json.gz')
    for key, record in used.items():
        reader.lang.lexicon[key] = record
        reader.lang.glosses[key] = record['label']
    return reader


def table(path):
    return [line.split(' | ') for line in path.read_text('utf8').splitlines()
            if line and not line.startswith('#')]


def key_from_label(name, es):
    if name in es:
        return name
    prefix='gal_'+name
    if prefix in es:
        return prefix
    matches=[k for k in es if re.fullmatch(re.escape(prefix)+r'_[a-z]{9,10}',k)]
    if len(matches)!=1:
        raise ValueError((name,matches))
    return matches[0]


def analyze(draft=False):
    from tools.riemann_source import setup_parser, parse
    from tools.conventional_reference import edition
    from tools.editorial_language import TOKEN
    es = entries()
    reader = language()
    lang = reader.lang
    known = set(lang.lexicon)
    edited = {}
    for keys, analysis, meaning in table(TABLE):
        for short in keys.split():
            key = key_from_label(short, es)
            assert key in es and key not in edited, key
            edited[key] = analysis, meaning
    setup_parser()
    ledger = WORK/'ledger.json.gz'
    assert sha(ledger) == json.loads((PACKAGE/'manifest.json').read_bytes())['editionLedgerSha256']
    units = {u['id']:u for u in load_gzip(ledger)['units']}
    results, diagnostics = {}, []
    def number_spans(text,analysis):
        spans=[]
        start=0
        for tok in TOKEN.findall(analysis):
            if not tok.startswith('unta_'):
                continue
            form=lang.word(tok)[0]
            if ' ' not in form:
                continue
            positions=[p for spelling in (form,lang.maxima(form)) if (p:=text.find(spelling,start))>=0]
            if not positions:
                raise ValueError((tok,text))
            pos=min(positions)
            start=pos+len(form)
            spans.append([pos,start])
        return spans

    for key, record in es.items():
        ex = record['example']
        u = units[ex['passage']]
        assert key in u['keys'] and ex['passage'] in record['acceptedPassages']
        assert [u[k] for k in ('text','analysis','source','gloss')] == [ex[k] for k in ('native','analysis','english','gloss')]
        analysis, meaning = edited.get(key, ('', ''))
        meaning = record['meaning'].strip() if meaning in ('','-') else meaning
        if not analysis or analysis == '-':
            analysis = ' '.join(reader.ordered(s,reader.analysis(s,meaning,-1),s)
                                for s in parse(dict(p=key,parse=meaning)))
            # Bare verbal definitions name the action. They address no reader.
            analysis=re.sub(r':imp\b',':inf',analysis)
        analysis = analysis.rstrip(' .') + ' .'
        try:
            d = lang.compile(analysis,initial=False)
        except ValueError as error:
            raise ValueError((key,analysis,str(error))) from error
        issues = sorted((set(d['keys'])-known-set(reader.nums)) | ({key} & set(d['keys'])))
        diagnostics.append([key,meaning,analysis,d['gloss'],' '.join(issues)])
        pos=record['pos']
        if key in ('gal_annual','gal_aristotelian','gal_copernican','gal_ptolemaic','gal_corruptible',
                   'gal_incorruptible','gal_generable','gal_ingenerable'):
            pos='modifier'
        if key.startswith('gal_rev_') and pos=='proper':
            pos='adverb' if record['label']=='thereupon' else 'noun'
        if key.startswith(('gal_sense_trundle_', 'gal_sense_hereafter_n')):
            pos='verb' if key.startswith('gal_sense_trundle_') else 'adverb'
        if key.startswith('gal_sense_loom_v'):
            pos='noun'
        results[key]=dict(id='galileo-'+key,form=record['form'],roman=record['roman'],
            label=record['label'],pos=pos,meaning=meaning,definition=d['text'],gloss=d['gloss'],
            definitionAnalysis=analysis,example=ex['native'],exampleEnglish=ex['english'],exampleGloss=ex['gloss'],
            examplePassage=ex['passage'],exampleNumbers=number_spans(ex['native'],ex['analysis']),
            definitionNumbers=number_spans(d['text'],analysis),registerKeys=[key],
            references=[f"Galileo, {ex['section']}, {ex['passage']}."])
    STAGE.mkdir(parents=True,exist_ok=True)
    (STAGE/'definitions.tsv').write_text('\n'.join('\t'.join(row) for row in diagnostics),'utf8')
    issues = [r for r in diagnostics if r[-1]]
    print(len(results),'entries;',len(issues),'definitions need vocabulary review',flush=True)
    if not draft:
        if issues:
            raise ValueError(issues[:3])
        work = edition('dictionary').work
        work.mkdir(parents=True,exist_ok=True)
        save_gzip(work/INTAKE,dict(lexiconSha256=sha(PACKAGE/'lexicon.json'),
                  ledgerSha256=sha(ledger),entries=results))


# Same referent and spelling in the earlier dictionary. Keep its definition
# and example, and append the separately attributed Galileo witness.
ATTESTATIONS = {
    'gal_name_elba':'sense-d0c6c7c9d53f624805',
    'gal_name_homer':'sense-49f852dbf015722e57',
    'gal_name_medici':'sense-2c2438313c8d907b2d',
    'gal_name_seneca':'sense-aecf469d02ba6f473f',
}


def extend_nodes(nodes,batch,kind):
    if batch['lexiconSha256'] != sha(PACKAGE/'lexicon.json'):
        raise ValueError('The Galileo dictionary intake and register differ.')
    selected = {k for _,_,keys in table(GROUPS) for k in keys.split()}
    by_form = {normalize(n['form']):n for n in nodes}
    for key,sense in batch['entries'].items():
        if key in QUOTATIONS or kind=='thesaurus' and key not in selected:
            continue
        spelling=normalize(sense['form'])
        node=by_form.get(spelling)
        if node is None:
            node=dict(id=len(nodes),form=sense['form'],roman=sense['roman'],label=sense['label'],
                      pos=sense['pos'],old=False,reads=[],galileoHead=True)
            nodes.append(node)
            by_form[spelling]=node
        if key in ATTESTATIONS:
            existing, = [r for r in node['reads'] if r['id']==ATTESTATIONS[key]]
            existing['references'] = [*existing['references'],*sense['references']]
            existing['galileoWitness']=sense
        else:
            assert not any(r['id']==sense['id'] for r in node['reads'])
            node['reads'].append(sense)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft',action='store_true')
    analyze(parser.parse_args().draft)
