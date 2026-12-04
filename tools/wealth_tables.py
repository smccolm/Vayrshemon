"""Map each 1776 table cell to its grid position and its native reading."""
import re


VULGAR={'¼':(1,4),'½':(1,2),'¾':(3,4),'⅓':(1,3),'⅕':(1,5),'⅘':(4,5)}
SEPARATOR=' │ '

def carried(value,is_carry):
    return '('+value+')' if is_carry and value else value


def grids(blocks):
    for block in blocks:
        if block['kind']=='note':
            yield from grids(block['blocks'])
        elif block['kind']=='table':
            grid={}
            for r,originals in enumerate(block['rows']):
                col=0
                for c in originals:
                    while (r,col) in grid:
                        col+=1
                    anchor=(r,col)
                    for y in range(r,r+c['rows']):
                        for x in range(col,col+c['cols']):
                            if (y,x) in grid or y>=len(block['rows']):
                                raise ValueError((block['tableId'],anchor,y,x))
                            grid[y,x]=(anchor,c)
                    col+=c['cols']
            width=max(x for _,x in grid)+1
            rendered=[]
            for r in range(len(block['rows'])):
                cells=[]
                for x in range(width):
                    ref=grid.get((r,x))
                    if ref is None:
                        # Some TCP rows stop before the right-hand edge of the table.
                        continue
                    (y,start),cell=ref
                    if x!=start:
                        continue
                    cells.append(dict(source=cell['value'],column=x+1,originRow=y+1,
                                      rowSpan=cell['rows'],colSpan=cell['cols'],isCarry=y!=r))
                source=SEPARATOR.join(carried(c['source'],c['isCarry']) for c in cells)
                rendered.append(dict(id=f"{block['id']}.r{r+1:03}",row=r+1,cells=cells,source=source))
            yield dict(id=block['tableId'],page=block['page'],sourceId=block['id'],width=width,rows=rendered)


def cell_analysis(text,headings):
    if text in headings:
        return headings[text]
    if not text or text=='—':
        return text
    if not re.fullmatch(r'[0-9,) /—¼½¾⅓⅕⅘]+',text):
        raise ValueError('Untranslated table cell '+repr(text))
    source=text.removesuffix(',')
    source=re.sub(r'(?<=\d),(?=\d{3}(?:\D|$))','',source)
    parts=[]
    for token in re.findall(r'\d+/\d+|\d+|[)—¼½¾⅓⅕⅘]',source):
        if token in VULGAR:
            n,d=VULGAR[token]
            parts.append(f'#{n}/{d}')
        elif token in (')','—'):
            parts.append(token)
        else:
            parts.append('#'+token)
    if ''.join(parts).replace('#','').replace(' ','')!=source.replace(' ',''):
        # Vulgar fractions are the only tokens whose spelling changes.
        expanded=''.join(f'{VULGAR[g][0]}/{VULGAR[g][1]}' if g in VULGAR else g for g in source if g!=' ')
        assert ''.join(parts).replace('#','')==expanded,(text,parts,expanded)
    assert parts
    return ' '.join(parts)+(',' if text.endswith(',') else '')


def compile_tables(blocks,headings,language,numbers):
    tables=list(grids(blocks))
    original_count=0
    for table in tables:
        for row in table['rows']:
            native=[]
            gloss=[]
            keys=[]
            analyses=[]
            for c in row['cells']:
                raw=cell_analysis(c['source'],headings)
                analysis=numbers(raw,'smith.'+row['id'],c['column'])
                result=language.compile(analysis)
                native.append(carried(result['text'],c['isCarry']))
                gloss.append(carried(result['gloss'],c['isCarry']))
                keys.extend(result['keys'])
                analyses.append(analysis)
                c.update(analysis=analysis,text=result['text'],gloss=result['gloss'])
                original_count+=int(not c['isCarry'])
            row.update(analysis=SEPARATOR.join(analyses),text=SEPARATOR.join(native),gloss=SEPARATOR.join(gloss),keys=keys)
    assert (len(tables),sum(len(t['rows']) for t in tables),original_count)==(19,409,2705)
    return tables
