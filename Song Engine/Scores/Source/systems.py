"""Open up the vertical space between vocal systems so the viewer can crop them independently."""
from engrave import *
def sheets(i):
    path=here/f'take-{i+1}-voices.ly'
    content=path.read_text(encoding='utf8')
    start=content.index('  ragged-last-bottom')
    stop=content.index(r'\score {',start)
    text=content[:start]+r'''  ragged-bottom = ##t
  ragged-last-bottom = ##t
  system-system-spacing.basic-distance = #46
  system-system-spacing.minimum-distance = #46
  top-system-spacing.basic-distance = #16
  oddHeaderMarkup = ##f
  evenHeaderMarkup = ##f
  oddFooterMarkup = ##f
  evenFooterMarkup = ##f
}
\header { tagline = ##f }
'''+content[stop:]
    (cache/f'lines-{i}.ly').write_text(text,encoding='utf8')
    subprocess.run([str(lily),'--ps','-dno-point-and-click','-o',f'lines-{i}',f'lines-{i}.ly'],cwd=cache,check=True)
if __name__=='__main__':
    for i in range(2):sheets(i)
