"""Match Smith's contents to the headings actually printed in the two volumes."""
import re


def wording(text):
    text=text.lower().replace('publick','public')
    labels={'first':'i','second':'ii','third':'iii','1st':'i','2d':'ii','3d':'iii','4th':'iv','1':'i'}
    text=re.sub(r'(?<=\s)(first|second|third|1st|2d|3d|4th|1)\.(?=\s|$)',lambda m:labels[m[1]]+' ',text)
    return re.findall(r'[a-z0-9]+',text)


def heading_analyses(data,contents_file,overrides):
    contents={}
    for line in contents_file.read_text(encoding='utf8').splitlines():
        key,end,analysis=line.split(' | ')
        if key!='contents':
            assert end=='$'
            contents[int(key.removeprefix('contents'))]=analysis
    rows={b['id']:b for b in data['blocks'] if b['kind']=='heading'}
    result={}
    for i,entry in enumerate(data['contents'],1):
        key=entry['target']
        if key in overrides or key not in rows:
            continue
        assert wording(entry['text'])==wording(rows[key]['text']),(key,entry['text'],rows[key]['text'])
        result[key]=contents[i]
    result.update(overrides)
    assert result.keys()==rows.keys() and len(result)==87
    return {key:result[key] for key in rows}
