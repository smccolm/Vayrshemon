"""Add the reviewed Riemann senses to the independent native dictionary."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import re

from tools.riemann_source import ROOT, WORK, setup_parser, parse
from tools.dictionary_lexicon import load_gzip, save_gzip

REGISTER = ROOT/'data/language/mathematical-prose'
PUBLISHED = ROOT/'Saves/Vayrshemon Dictionary/Working'
STAGE = ROOT/'.local/riemann-dictionary'
ARTICLES = PUBLISHED/'riemann-senses.json.gz'
# These English alternatives share both their native headword and denotation.
ALIASES={'math_disc':'math_disk','math_log':'math_logarithm','math_least_upper_bound':'math_supremum'}


def register():
    entries = json.loads((REGISTER/'lexicon.json').read_bytes())['entries']
    assert entries == json.loads((WORK/'dictionary-additions.json').read_bytes())['entries']
    return entries


def parse_definitions():
    STAGE.mkdir(exist_ok=True,parents=True)
    entries = register()
    source = [dict(p=k,parse=e['meaning'].strip()) for k,e in entries.items()]
    with ProcessPoolExecutor(max_workers=8,initializer=setup_parser) as pool:
        parsed = dict(zip(entries,pool.map(parse,source,chunksize=8),strict=True))
    save_gzip(STAGE/'definitions-parse.json.gz',parsed)


def language(entries):
    from tools.riemann_language import Register
    from tools.riemann_working import Translator
    r=Register()
    r.lang.lexicon.update(load_gzip(WORK/'compiled-language.json.gz'))
    r.lang.lexicon.update(entries)
    r.entries.update(entries)
    for key,e in entries.items():
        r.lang.glosses[key]=e['label']
        r.byword[e['label']]=key
    t=Translator(r)
    t.chapter=0
    return t


def table(name):
    return [tuple(x.strip() for x in line.split('|')) for line in (REGISTER/name).read_text('utf8').splitlines()
            if line.strip() and not line.startswith('#')]


def definitions(final=False):
    entries=register()
    t=language(entries)
    parsed=load_gzip(STAGE/'definitions-parse.json.gz')
    syntax={}
    known=set(t.lang.lexicon)
    issues={}
    register_keys={v['label']:k for k,v in entries.items()}
    paraphrases=dict(table('dictionary-paraphrases.txt'))
    readings=dict(table('dictionary-definition-readings.txt'))
    assert readings.keys()<=register_keys.keys()
    names={f'math_{k}':(a,en) for k,a,en in table('dictionary-name-readings.txt')}
    assert names.keys()=={k for k,e in entries.items() if e['pos']=='proper'}
    numerals={'one_thousand':1000,'nine_hundred_ninety_nine':999,'one_num':1,'zero':0,'two':2,'three':3,'four':4}
    explicit={'its':'it:g','they':'it:pl','frobenius':'math_name_frobenius','rham':'math_name_rham',
              'mangoldt':'math_name_mangoldt','galois':'math_name_galois','dirichlet':'math_name_dirichlet',
              'witt':'math_name_witt','at_most':'math_at_most','prime_adic':'math_prime math_adic',
              'connection_on_bundle':'math_operator of math_covariant:m math_derivative',
              'momentum_variable':'math_name_fourier:m math_variable',
              'translation_invariant':'math_invariant under math_translation','number_field':'math_number_field'}
    def authored(analysis,key):
        parts=[]
        for tok in analysis.split():
            if tok in ('.',',',':',';','?'):parts.append(tok);continue
            owner,sep,tok=tok.rpartition('/')
            if owner=='its':owner='it'
            lemma,colon,ending=tok.partition(':')
            if lemma=='@':k=key
            elif lemma in numerals:k=t.number(numerals[lemma])
            elif lemma in explicit:k=explicit[lemma]
            elif lemma in register_keys:k=register_keys[lemma]
            elif 'math_name_'+lemma in entries:k='math_name_'+lemma
            elif lemma in known:k=lemma
            elif lemma in t.reg.names:k=t.reg.names[lemma]
            else:k=t.reg.key(lemma)
            parts.append((owner+sep if sep else '')+k+(colon+ending if colon else ''))
        return ' '.join(parts)
    extra={}
    if final:
        extra=json.loads((STAGE/'definition-diagnostics.json').read_bytes())['new']
    def recast(a,k):
        a=re.sub(r'\bit math_s(?::[a-z]+)*\b','it:g',a)
        def replace(match):
            stem,ending=match[1],match[2]
            label=extra.get(stem)
            if label not in paraphrases:label=stem.removeprefix('math_')
            if label not in paraphrases:return match[0]
            expression=authored(paraphrases[label],k)
            if ':' in expression.split()[-1] and ending in (':m',':gn',':cv',':psv:m'):ending=''
            return expression+ending
        return re.sub(r'\b(math_[\w]+)((?::[a-z]+)*)',replace,a)
    for key,e in entries.items():
        t.paragraph=key
        parts=[]
        try:
            if final and key in names:
                parts=[authored(names[key][0]+' .',key)]
            elif final and e['label'] in readings:
                parts=[authored(readings[e['label']],key)]
            elif e['pos']=='proper':
                parts=['name of person in this book .']
            else:
                for sent in parsed[key]:
                    ti={(w[6],w[7]):w[2] for w in sent}
                    parts.append(t.sentence(sent,independent=ti))
            analysis=' '.join(parts)
            if final:
                analysis=recast(analysis,key)
            native=t.lang.compile(analysis,initial=False)
            if final:
                missing=set(native['keys'])-known-set(t.nums)
                if missing:raise ValueError(sorted(missing))
            syntax[key]=dict(analysis=analysis,native=native['text'],gloss=native['gloss'])
        except Exception as ex:
            issues[key]=[str(ex),parts]
    generated={k:v['label'] for k,v in t.reg.entries.items() if k not in known}
    out='definition-final-diagnostics.json' if final else 'definition-diagnostics.json'
    (STAGE/out).write_text(json.dumps(dict(issues=issues,new=generated),ensure_ascii=False,indent=1),encoding='utf8')
    save_gzip(STAGE/('definitions-final.json.gz' if final else 'definitions-draft.json.gz'),syntax)
    if final:
        assert all(t.lang.lexicon[k]['form']==e['form'] and t.lang.glosses[k]==e['label'] for k,e in entries.items())
        examples={}
        for label,analysis,english in table('dictionary-examples.txt'):
            key=register_keys[label]
            a=authored(analysis,key); native=t.lang.compile(a)
            missing=set(native['keys'])-known-set(t.nums)
            if missing:raise ValueError(('Missing example vocabulary',label,missing))
            assert key in native['keys']
            examples[key]=dict(analysis=a,text=native['text'],gloss=native['gloss'],source=english,missing=sorted(missing))
        save_gzip(STAGE/'composed-examples.json.gz',examples)
    print('Definitions',len(syntax),'errors',len(issues),'extra stems',len(generated))
    if final and issues:raise ValueError('Unresolved definition keys. See '+str(STAGE/out))


def make_articles():
    from tools.dictionary_corpus import sha
    from tools.dictionary_lexicon import numeric
    from tools.editorial_language import TOKEN
    from tools.conventional_reference import edition
    entries=register()
    meanings=load_gzip(STAGE/'definitions-final.json.gz')
    made=load_gzip(STAGE/'composed-examples.json.gz')
    ledger=WORK/'ledger.json.gz'
    receipt=json.loads((WORK/'Editorial review/passage-comparison-summary.json').read_bytes())
    assert sha(ledger)==receipt['ledgerSha256'] and meanings.keys()==entries.keys()
    units=load_gzip(ledger)['units']
    bykey=defaultdict(list)
    cited=dict(table('dictionary-passage-examples.txt'))
    byid={u['id']:u for u in units}
    for u in units:
        if u['kind']!='prose':continue
        for key in set(u['keys'])&entries.keys():bykey[key].append(u)
    def score(u):
        english=u['source'];words=english.split()
        dependent=bool(re.match(r'^(?:It|This|These|They|That|Those|Then|Thus|Hence|Indeed|Again|Here|There|In particular|For this|The same)\b',english))
        finite=any(re.search(r':(?:gn|pr|pa|imp)(?:\b|:)',w) for w in u['analysis'].split())
        return (not finite,not english.endswith(('.','?')),len(words)<5,dependent,abs(len(words)-13),len(u['text']),u['id'])
    lang=language(entries).lang
    @lru_cache(None)
    def number_surface(token):
        key=token.split(':')[0]
        if key not in lang.lexicon:lang.lexicon[key]=numeric(key)
        return lang.word(token)[0]
    def number_spans(text,analysis):
        spans=[];start=0
        for tok in TOKEN.findall(analysis):
            if not tok.startswith('unta_'):continue
            form=number_surface(tok)
            if ' ' not in form:continue
            options=[loc for v in (form,lang.maxima(form)) if (loc:=text.find(v,start))>=0]
            assert options,(text,tok)
            index=min(options);start=index+len(form);spans.append([index,start])
        return spans
    result={}
    names={f'math_{k}':en for k,_,en in table('dictionary-name-readings.txt')}
    for key,e in entries.items():
        references=[]
        if key in made:
            assert not made[key]['missing'] and not bykey[key]
            ex=made[key]
            references.append('Dictionary example composed for the Riemann mathematical register.')
            if e.get('sourceUnits'):references.append('Riemann heading '+e['sourceUnits'][-1]+'.')
            witness=None
        else:
            assert bykey[key],key
            ex=byid[cited[key]] if key in cited else min(bykey[key],key=score)
            assert key in ex['keys'] and ex['kind']=='prose'
            witness=ex['id']
            references.append('Riemann, '+ex['chapter'].lower()+', passage '+witness+'.')
        d=meanings[key]
        result[key]=dict(id=e['semanticId'],form=e['form'],roman=e['roman'],label=e['label'],pos=e['pos'],
                         meaning=names.get(key,e['meaning']),definition=d['native'],gloss=d['gloss'],definitionAnalysis=d['analysis'],
                         example=ex['text'],exampleEnglish=ex['source'],exampleGloss=ex['gloss'],exampleAnalysis=ex['analysis'],
                         examplePassage=witness,references=references,definitionNumbers=number_spans(d['native'],d['analysis']),
                         exampleNumbers=number_spans(ex['text'],ex['analysis']))
    work=edition('dictionary').work
    work.mkdir(parents=True,exist_ok=True)
    save_gzip(work/ARTICLES.name,dict(registerSha256=sha(REGISTER/'lexicon.json'),manuscriptSha256=receipt['nativeSha256'],
                                      ledgerSha256=sha(ledger),entries=result))
    print('Verified',len(result),'senses,',len(result)-len(made),'manuscript examples,',len(made),'composed examples.')


def extend_nodes(nodes,batch):
    from tools.dictionary_corpus import normalize,sha
    assert sha(REGISTER/'lexicon.json')==batch['registerSha256']
    assert batch['entries'].keys()==register().keys()
    heads={normalize(n['form']):n for n in nodes}
    assert len(heads)==len(nodes)
    readings=batch['entries']
    for key,r in readings.items():
        if key in ALIASES:continue
        spelling=normalize(r['form'])
        if spelling not in heads:
            n=dict(id=len(nodes),form=r['form'],roman=r['roman'],label=r['label'],pos=r['pos'],old=False,
                   reads=[],riemannHead=True)
            nodes.append(n);heads[spelling]=n
        n=heads[spelling]
        assert all(s['id']!=r['id'] for s in n['reads'])
        sense={k:r[k] for k in ('id','label','definition','gloss','meaning','example','exampleEnglish','exampleGloss',
                                 'references','definitionNumbers','exampleNumbers')}
        sense['registerKeys']=[key]
        for alternate,main in ALIASES.items():
            if main!=key:continue
            a=readings[alternate]
            assert normalize(a['form'])==spelling
            sense['registerKeys'].append(alternate)
            sense['label']+=' / '+a['label']
            sense['meaning']+=' Also written “disc” in English.' if alternate=='math_disc' else (
                ' The English abbreviation is “log”.' if alternate=='math_log' else ' Also called the least upper bound.')
            shift=len(sense['example'])+1
            sense['exampleNumbers']=[*sense['exampleNumbers'],*[[i+shift,j+shift] for i,j in a['exampleNumbers']]]
            for col in ('example','exampleEnglish','exampleGloss'):sense[col]+=' '+a[col]
            sense['references']=[*sense['references'],*a['references']]
        n['reads'].append(sense)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('intake','parse','definitions','articles'),default='intake',nargs='?')
    parser.add_argument('--final',action='store_true',help='Compile and validate the edited definition and example readings.')
    args=parser.parse_args()
    if args.action in ('intake','parse'):parse_definitions()
    if args.action=='intake':
        definitions()
        definitions(final=True)
    elif args.action=='definitions':definitions(args.final)
    if args.action in ('intake','articles'):make_articles()
