"""Test the Smith contents in Reader and Workbench and compare native pages with the duplex PDF."""
from io import BytesIO
import subprocess

from PIL import Image
from PySide6.QtWidgets import QApplication

from tools import wealth_print as smith
from tools.paradise_lost_print_proof import prove


def sample_pages():
    receipt = smith.sc.read(smith.STAGE / 'edition-manifest.json')
    state = smith.sc.unpack(smith.sc.read(smith.STAGE / smith.NATIVE))['state']
    page = {p['pageId']: i for i, p in enumerate(state['pages'], 1)}
    units = {u['id']: page[u['fragments'][0]['pageId']] for u in state['printEdition']['verses']}
    selected = {1, 3, *receipt['contentsNativePages'], receipt['firstNumberedNativePage'], receipt['nativePages']}
    for entry in receipt['openingTitles']:
        if entry['label'].startswith('BOOK '):
            selected.add(entry['printedFolio'] + receipt['firstNumberedNativePage'] - 1)
    for table in ('1.1','1.10','2.1','2.2','2.3','2.4'):
        selected.update(receipt['tableNativePages'][table])
    for uid in ('smith.v1-3729-658.r007', 'smith.v2-1878-874.003', 'smith.v2-1970-929.004',
                'smith.v2-2357-1047.002', 'smith.v2-2359-1050.006', 'smith.v2-2475-1090.001'):
        selected.add(units[uid])
    return selected


def check_blanks():
    state = smith.sc.unpack(smith.sc.read(smith.STAGE / smith.NATIVE))['state']
    specs = state['printEdition']['pages']
    blank_pages = [1] + [n + 1 for n, p in enumerate(state['pages'], 1) if specs[p['pageId']]['kind'] == 'blank']
    for page in blank_pages:
        raster = subprocess.run(['pdftoppm', '-f', str(page), '-l', str(page), '-singlefile', '-r', '72',
                                 '-gray', '-png', str(smith.STAGE / smith.PDF)], check=True, capture_output=True)
        with Image.open(BytesIO(raster.stdout)) as im:
            assert im.size == (612, 792) and im.convert('L').getextrema() == (255, 255), page
    path = smith.STAGE / 'proof-validation.json'
    receipt = smith.sc.read(path)
    receipt['blankPDFPagesChecked'] = blank_pages
    smith.sc.write(path, receipt)


if __name__ == '__main__':
    app = QApplication([])
    prove(smith, sample_pages())
    check_blanks()
