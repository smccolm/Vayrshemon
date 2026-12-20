"""Create the portable four-column style sheet from the author's reference spread."""
import json
from vayrshemon.book_fonts import ROOT,select
from vayrshemon.fonts import FontRegistry
from vayrshemon.native_storage import unpack


def main():
    original=ROOT/'Saves/Archive/Black on white.vay'
    state=unpack(json.loads(original.read_bytes()))['state']
    registry=FontRegistry(ROOT,None)
    plan=select(registry,state,production=True)
    plan.apply(state)
    state.pop('language')
    state.update(title='Vayrshemon four-column template',revision=0)
    for row in state['fontSources']:
        if row['fontId'] in registry.bundled:
            row['path']='data/runtime-fonts/'+registry.bundled[row['fontId']]['file']
        else:
            row['path']=row['path'].replace(str(ROOT)+'\\','').replace('\\','/')
            if not row['path'].startswith('data/book-fonts/'):
                raise ValueError('Unpackaged template font')
    for page in state['pages']:
        for frame in page['frames']:
            content=frame['content']
            doc=content['document']
            doc.update(title=state['title'], revision=0)
            story,=doc['stories']
            block=story['blocks'][0]
            run=block['runs'][0]
            run['sourceText' if run['type']=='legacy' else 'text']='a'
            block['runs']=[run]
            story['blocks']=[block]
            content['paragraphs']=content['paragraphs'][:1]
            content['characters']=[]
    (ROOT/'data/book-fonts/four-column.json').write_text(
        json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
