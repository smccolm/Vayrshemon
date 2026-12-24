from session import *
def catalog(n):
    return list({r['reading']:r for sec in scores[n]['sections'] for r in sec['rows']}.values())
if __name__=='__main__':
    for n in sys.argv[1:] or editions:
        print(n,scores[n]['title'],scores[n]['english'],scores[n]['native'])
        rr=catalog(n)
        for i,r in enumerate(rr):
            print(i,r['reading'],'/',r['meaning'],'/',r['gloss'])
        print(' / '.join(' '.join(str(rr.index(next(u for u in rr if u['reading']==r['reading']))) for r in sec['rows']) for sec in scores[n]['sections']))
