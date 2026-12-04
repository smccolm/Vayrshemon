"""Prepare Smith's 1776 English reading text and retain the source structure for composition."""
from pathlib import Path
from hashlib import sha256
from html import escape
from collections import Counter
import json
import re

from lxml import etree as ET
from lxml import html


ROOT = Path(__file__).resolve().parents[1]
TITLE = "The Wealth of Nations"
BOOK = ROOT / "Saves" / (TITLE + " - Four-Column Progressive Edition")
WORK = BOOK / "Working"
SOURCE = ROOT / "Inputs/Sources/Adam Smith - The Wealth of Nations (1776, combined).html"
XML_HASHES = ("e1d7643aebdd377fc3a8bc19806d2d47f917b53efef1672f7701f246b3523bf5",
              "94621cb8728439f3bae8c782b93f33d068d60659f88c44520c8a2abf61b0cd43")


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def normalize(s):
    return " ".join(re.sub("∣\\s*", "", s).split())


def inner(node):
    return normalize("".join(node.itertext()))


def prepare(volume):
    path = WORK / "Witnesses" / f"vol{volume}.xml"
    assert sha256(path.read_bytes()).hexdigest() == XML_HASHES[volume-1]
    doc = ET.parse(str(path))
    repairs = []

    def repair(xpath, old, new, locator, reason):
        matches = [x for x in doc.xpath(xpath) if old in str(x)]
        assert len(matches) == 1 and str(matches[0]).count(old) == 1, (locator, old, matches)
        x = matches[0]
        attr = "tail" if x.is_tail else "text"
        setattr(x.getparent(), attr, str(x).replace(old, new))
        repairs.append(dict(volume=volume, page=locator, before=old, after=new, reason=reason))

    if volume == 1:
        introduction = '//FRONT/DIV1[@TYPE="introduction"]//text()'
        repair(introduction, "ginally supplied it", "ginally supplies it", 1, "Present tense in the printed opening sentence")
        repair(introduction, "whom confume", "whom consume", 2, "Printed long s")
        repair('//EEBO/TEXT/BODY//text()', "soem to have afforded", "seem to have afforded", 25, "Printed reading in the account of Egyptian canals")
        repair('//EEBO/TEXT/BODY//text()', "Abyssmia", "Abyssinia", 28, "Place name in the passage on salt as money")
        repair('//EEBO/TEXT/BODY//text()', 'to do so far a long time', 'to do so for a long time', 40, 'Printed preposition in the paragraph on the American mines')
        repair('//EEBO/TEXT/BODY//text()', 'purchases and fales', 'purchases and sales', 45, 'Printed long s in sales')
        repair('//EEBO/TEXT/BODY//text()', 'sort of uncertainly', 'sort of uncertainty', 55, 'The printed word ends in ty')
        repair('//EEBO/TEXT/BODY//text()', 'employs the spinngers', 'employs the spinners', 62, 'Printed occupation in the textile comparison')
        repair('//EEBO/TEXT/BODY//text()', 'produce te labourer', 'produce the labourer', 79, 'Printed article before labourer')
        repair('//EEBO/TEXT/BODY//text()', 'so¦much', 'so much', 82, 'Separate words across a line ending')
        repair('//EEBO/TEXT/BODY//text()', 'countries which border upon England', 'counties which border upon England', 93, 'The printed wage comparison names the Scottish counties bordering England')
        repair('//EEBO/TEXT/BODY//text()', 'active, diligent, and expeditions', 'active, diligent, and expeditious', 100, 'The printed adjective describes the speed of the workmen')
        repair('//EEBO/TEXT/BODY//text()', 'much saster than his stock', 'much faster than his stock', 140, 'Printed faster in the comparison of credit with stock')
        repair('//EEBO/TEXT/BODY//text()', 'so¦far', 'so far', 122, 'Separate words across a line ending')
        for phrase,page in [('forty∣four guineas',49),('one∣half more',126),('ground∣floor',146),
                            ('well∣cultivated',204),('one∣third of an ounce',241),
                            ("butcher's∣meat",284),('opera∣singers',401),('home∣consumption',448),('home∣market',454)]:
            repair('//EEBO/TEXT/BODY//text()',phrase,phrase.replace('∣','-'),page,'Keep the printed hyphen between complete words when reflowing this line')
        repair('//EEBO/TEXT/BODY//text()', "''value in ''use;'' the other, ''value in exchange.''",
               "“value in use;” the other, “value in exchange.”", 34,
               "Set the two quoted terms in running text. The press repeated an opening quote on the new line before use.")
        repair('//TABLE[.//CELL="1731,"][.//CELL="10)"]//CELL/text()', "3⅓", "3⅕", 325, "BPL printed average for 1731–1740")
        repair('//NOTE/text()', "Scotiae.", "Scotiæ.", 357, "Printed ligature")
    else:
        def prose(old, new, page, why):
            repair("//EEBO/TEXT/BODY//text()", old, new, page, why)
        prose("stock or immoveable property from the living", "stock or moveable property from the living", 467, "Printed erratum")
        prose("taxed at three shillings a bushel", "taxed at three shillings and four-pence a bushel", 488, "Printed erratum")
        prose('properly fuited to the market', 'properly suited to the market', 19, 'Printed long s in suited')
        prose('farmer to exercife', 'farmer to exercise', 115, 'Printed long s in exercise')
        prose('tobacco fends every year', 'tobacco sends every year', 528, 'Printed long s in sends')
        prose('per¦cent', 'per cent', 578, 'Separate words across a line ending')
        # The transcription put a full-size numerator immediately after the pence.
        # The printing distinguishes whole pence from the stacked fraction.
        for old, new, page in [
            ('5s. 61/12d.', '5s. 6¹⁄₁₂d.', 553),
            ('1s. 35/6d.', '1s. 3⅚d.', 553),
            ('17s. 113/12d. the capital', '17s. 11³⁄₁₂d. the capital', 553),
            ('17s. 113/12d. from it', '17s. 11³⁄₁₂d. from it', 553),
            ('3s. 47/12d.', '3s. 4⁷⁄₁₂d.', 553),
            ('18s. 61/6d.', '18s. 6⅙d.', 553),
            ('12s. 215/44d.', '12s. 2¹⁵⁄₄₄d.', 554),
            ('3s. 117/8d.', '3s. 11⅞d.', 554),
            ('16s. 97/8d.', '16s. 9⅞d.', 554),
        ]:
            prose(old, new, page, 'Match the printed whole pence and fractional penny as separate quantities in one mixed number')
        prose("Mr. Calcrast's accounts", "Mr. Calcraft's accounts", 555, 'The scan names the army agent Calcraft')
        prose('ordinary revenue of the stage', 'ordinary revenue of the state', 555, 'The printed account names the state')
        prose('dissipate and destroy it. When it becomes necessary for a state to dissipate and destroy it. When it becomes necessary for a state to',
              'dissipate and destroy it. When it becomes necessary for a state to', 564,
              'The transcription duplicated the last line of the page. The scan prints it once, with declare as the catchword.')
        prose('clergy than among the lay∣lords', 'clergy than among the lay-lords', 392, 'The same page prints lay-lords both within a line and across a line ending')
        for phrase,page in [('third∣part',132),('greatest lay∣lords',392),('the land∣tax by the 4th',426),
                            ('long∣run',437),('receiver∣general',463),('above∣mentioned',493),
                            ('a land∣tax which really',570),('rent∣roll',570),('paper∣money',578)]:
            prose(phrase,phrase.replace('∣','-'),page,'Keep the printed hyphen between complete words when reflowing this line')
        repair('//TABLE//CELL/text()', "336,776", "356,776", 509, "1772 additional malt tax in the scan")
        repair('//ROW[CELL="657,357"]/CELL/text()', "8¾", "8¼", 509, "1775 malt tax pence in the scan")
        for old, new, page in [
            ("See Book I. Chap. I. N n 2", "See Book I. Chap. I.", 275),
            ("Droits. p. 210,241.", "Droits, p. 240, 241.", 429),
            ("Memories concernant les Droits", "Memoires concernant les Droits", 450),
            ("de l' impôt", "de l’impôt", 468),
            ("arenearly thesame", "are nearly the same", 67),
            ("every∣different Species", "every different Species", 479),
            ("ARTICLES I. and II.", "ARTICLES I. and II. ", 467),
        ]:
            prose(old, new, page, "Reading against the original page")
        for x, repl, page, reason in zip(doc.xpath("//GAP"), ["αποικια", "t", ""], [148,435,533],
                ["Unaccented Greek as printed", "Letter in Droits in the printed citation",
                 "Both first-edition copies show Bu before a word space. The reading is retained. Context suggests But."], strict=True):
            repairs.append(dict(volume=2, page=page, before=x.get("DISP"), after=repl, reason=reason))
            x.tail = repl + (x.tail or "")
    scan_readings = {
        1: [
            (155, "wages of the carriers of sailors", "wages of the carriers or sailors"),
            (166, "was to sell such a price", "was to sell such a bargain for such a price"),
            (176, "every particular country, both these", "every particular county, both these"),
            (180, "part of the price-of that", "part of the price of that"),
            (181, "THERE, are some parts", "THERE are some parts"),
            (199, "with profit, tho cultivation of rice", "with profit, the cultivation of rice"),
            (228, "Julius Caesar till the discovery", "Julius Cæsar till the discovery"),
            (229, "to have though it sufficient", "to have thought it sufficient"),
            (242, "2 l. 11 s. od. ⅓; which is only 1 s. od. ⅓", "2 l. 11 s. 0d. ⅓; which is only 1 s. 0d. ⅓"),
            (247, "some effect event upon", "some effect even upon"),
            (250, "1l. 138. 9⅘d.", "1l. 13s. 9⅘d."),
            (250, "1,514,9621. 17s.", "1,514,962l. 17s."),
            (250, "324,1761. 10s.", "324,176l. 10s."),
            (273, "what 661. 13s.", "what 66l. 13s."),
            (273, "what 881. 17s.", "what 88l. 17s."),
            (279, "the Swedish travellor", "the Swedish traveller"),
            (279, "so much mended-through", "so much mended through"),
            (330, "which supplied his immediate", "which supplies his immediate"),
            (357, "411,117l. ros. 9d.", "411,117l. 10s. 9d."),
            (386, "in 1710,501,448 l.", "in 1710, 501,448 l."),
            (197, "more diffioult", "more difficult"),
            (221, "commercial and civilzed", "commercial and civilized"),
            (258, "upon accout both", "upon account both"),
            (261, "13,984,185; ¾ piastres", "13,984,185 ¾ piastres"),
            (262, "countries of the would where", "countries of the world where"),
            (389, "even againt that", "even against that"),
            (419, "Julius Caesar, when its inhabitants", "Julius Cæsar, when its inhabitants"),
            (442, "like the workmen in manufacturers", "like the workmen in manufactures"),
            (447, "seems searce ever", "seems scarce ever"),
            (467, "that of scx, and that of age", "that of sex, and that of age"),
            (469, "left their poverty should render it ridiculous", "lest their poverty should render it ridiculous"),
            (476, "flackened their setters", "slackened their fetters"),
            (496, "when they fat down on the floor", "when they sat down on the floor"),
            (500, "the siner manufactures", "the finer manufactures"),
            (504, "forefight of that great revolution", "foresight of that great revolution"),
            (509, "and manufacturers, is all", "and manufactures, is all"),
        ],
        2: [
            (31, "of less secured", "or less secured"),
            (49, "someof our manufactures", "some of our manufactures"),
            (55, "strongthening", "strengthening"),
            (63, "elipt, or otherwise degraded", "clipt, or otherwise degraded"),
            (65, "fix hundred gilders", "six hundred gilders"),
            (76, "how unnecesary", "how unnecessary"),
            (81, "the soldiers. I have frequently", "the soldiers, I have frequently"),
            (102, "a losting trade", "a losing trade"),
            (104, "British made fail-cloth", "British made sail-cloth"),
            (107, "must always fell", "must always sell"),
            (108, "general to fell their corn", "general to sell their corn"),
            (112, "kidders or carries", "kidders or carriers"),
            (141, "to be difused", "to be disused"),
            (142, "In the seignorage had", "IF the seignorage had"),
            (144, "go into difuse", "go into disuse"),
            (150, "project of failing", "project of sailing"),
            (150, "He failed from the port", "He sailed from the port"),
            (151, "sight resemblance", "slight resemblance"),
            (156, "who failed to America", "who sailed to America"),
            (159, "pay those high wages..", "pay those high wages."),
            (163, "defeat of miscarriage", "defeat or miscarriage"),
            (171, "opened, indeed;", "opened, indeed,"),
            (176, "By consining", "By confining"),
            (177, "the consinement", "the confinement"),
            (213, "greatly beneficials though", "greatly beneficial; though"),
            (217, "at all timesless abundant", "at all times less abundant"),
            (239, "than what would otherwise have gone to it:", "than what would otherwise have gone to it."),
            (239, "It it is employed in the carrying trade", "If it is employed in the carrying trade"),
            (247, "those goods seldom be equal", "those goods could seldom be equal"),
            (247, "continent of America Africa, however", "continent of America. Africa, however"),
            (266, "highest degred of prosperity", "highest degree of prosperity"),
            (267, "cheapness of the manufacturers of those landed nations", "cheapness of the manufactures of those landed nations"),
            (268, "either in agriculture or in manufacturers", "either in agriculture or in manufactures"),
            (293, "is at no fort of expence", "is at no sort of expence"),
            (305, "to disband that army. vanquished", "to disband that army. It vanquished"),
            (308, "Dioelesian, according to others, Constantine, first;", "Dioclesian, according to others, Constantine, first"),
            (345, "scholarships, exhibitions, burasa∣ries", "scholarships, exhibitions, bursa∣ries"),
            (379, "their own case and comfort", "their own ease and comfort"),
            (380, "freefrom every mixture", "free from every mixture"),
            (381, "distinction or ranks", "distinction of ranks"),
            (396, "collatinig", "collating"),
            (396, "safely be pre∣fumed", "safely be pre∣sumed"),
            (404, "well∣endowed churches", "well-endowed churches"),
            (407, "nine hundred and forty∣four", "nine hundred and forty-four"),
            (408, "prosess himself", "profess himself"),
            (421, "well∣improved and well-cultivated", "well-improved and well-cultivated"),
            (424, "oceasioned by a particular tax", "occasioned by a particular tax"),
            (437, " By 1727, this assessment", ". By 1727, this assessment"),
            (438, "church∣tythe", "church-tythe"),
            (441, "other tax∣gatherers", "other tax-gatherers"),
            (448, "ground∣rents of uninhabited houses", "ground-rents of uninhabited houses"),
            (472, "sale of ground∣rents", "sale of ground-rents"),
            (473, "upon the sale of land, Stamp duties", "upon the sale of land. Stamp duties"),
            (485, "price of porten", "price of porter"),
            (40, "But thought the free importation", "But though the free importation"),
            (27, "have prooured them", "have procured them"),
            (103, "in the actual production", "in the actual state of production"),
            (119, "When the soarcity", "When the scarcity"),
            (138, "mint price, or 461. 14s. 6d. was then about 471. 14s.", "mint price, or 46l. 14s. 6d. was then about 47l. 14s."),
            (139, "no more than 461. 14s. 6d.", "no more than 46l. 14s. 6d."),
            (139, "between 471. 14s. and 481.", "between 47l. 14s. and 48l."),
            (153, "adventurers importe into", "adventurers imported into"),
            (157, "savage and harbarous", "savage and barbarous"),
            (171, "at a particular seasorr", "at a particular season"),
            (212, "with a neigh∣buring", "with a neigh∣bouring"),
            (221, "made the furst discovery", "made the first discovery"),
            (222, "goods which tey wanted", "goods which they wanted"),
            (407, "68,5141. 1s. 5d.", "68,514l. 1s. 5d."),
            (408, "whole expense of the church", "whole expence of the church"),
            (422, "causes of expense", "causes of expence"),
            (422, "necessary expense of any", "necessary expence of any"),
            (422, "that this expense must", "that this expence must"),
            (434, "their own judgment", "their own judgement"),
            (458, "the Iate prince", "the late prince"),
            (542, "925,1761. 9s.", "925,176l. 9s."),
            (542, "922,029 l. 6s. od.", "922,029 l. 6s. 0d."),
            (550, "to marry thir equals", "to marry their equals"),
            (572, "or accoding to the different ages", "or according to the different ages"),
            (577, "different artioles of", "different articles of"),
        ],
    }
    for page, old, new in scan_readings[volume]:
        repair("//EEBO/TEXT/BODY//text()", old, new, page, "Transcription checked visually against the 1776 Boston Public Library page")
    return doc, repairs


def table_data(table):
    rows = []
    for row in table.findall("ROW"):
        cells = []
        for c in row.findall("CELL"):
            val = inner(c)
            cells.append(dict(value=val, rows=int(c.get("ROWS",1)), cols=int(c.get("COLS",1)), label=c.get("ROLE")=="label"))
        rows.append(cells)
    return rows


def collect(doc, volume):
    blocks, notes, toc_targets = [], [], []
    text = doc.find(".//EEBO/TEXT")
    note_numbers = {n:i for i,n in enumerate(text.iter("NOTE"),1)}
    book, chapter = 0, 0
    table_count = 0
    block_number = 0

    def row(kind, value, line, output, **attrs):
        nonlocal block_number
        block_number += 1
        item = dict(id=f"v{volume}-{line}-{block_number}", kind=kind, book=book, chapter=chapter,
                    text=value, **attrs)
        output.append(item)
        return item

    def visit(el, output):
        nonlocal book, chapter, table_count
        tag = el.tag
        if tag in ("PB", "GAP"):
            return
        if tag.startswith("DIV") or tag in ("TEXT","BODY") or tag=="Q" and el.find("TEXT") is not None:
            if el.get("TYPE")=="book":
                book, chapter = int(el.get("N")), 0
            if el.get("TYPE")=="chapter":
                chapter = int(el.get("N"))
            for child in el:
                visit(child, output)
            return
        if tag == "TABLE":
            table_count += 1
            if el.find("HEAD") is not None:
                visit(el.find("HEAD"), output)
            page = int(el.xpath("preceding::PB[1]/@N")[0])
            if volume==2 and table_count in (2,3):
                page = (68,509)[table_count-2]
            row("table", "", el.sourceline, output, tableId=f"{volume}.{table_count}",
                page=page, rows=table_data(el))
            return
        if tag=="TRAILER" and volume==1:
            return
        if tag not in ("P","HEAD","TRAILER","NOTE","Q"):
            raise ValueError((tag,el.sourceline))
        if tag=="HEAD" and el.getparent().tag in ("BODY",) or (
                tag=="HEAD" and el.getparent().get("TYPE")=="introduction" and volume==1 and not book):
            return
        segments=[]
        pending=[]
        def flush():
            marked=normalize("".join(segments))
            val=normalize(re.sub("[\ue000-\ue003]", "", marked))
            segments.clear()
            if val:
                special = val.startswith("I CANNOT conclude this chapter concerning bounties")
                heading = tag=="HEAD" or (not book and val.startswith("INTRODUCTION AND PLAN OF THE WORK"))
                r=row("heading" if heading else "trailer" if tag=="TRAILER" else "paragraph",
                      val, el.sourceline, output)
                if marked != val:
                    r["styledText"]=marked
                if heading or special:
                    toc_targets.append(r)
            while pending:
                node=pending.pop(0)
                note_id=f"{volume}-{note_numbers[node]}"
                content=[]
                visit(node,content)
                output.append(dict(id="note-"+note_id,kind="note",book=book,chapter=chapter,
                                   mark=node.get("N"),page=int(node.xpath('preceding::PB[1]/@N')[0]),
                                   blocks=content))
                notes.append(note_id)
        def mixed(node):
            segments.append(node.text or "")
            for ch in node:
                if ch.tag in ("PB","GAP"):
                    pass
                elif ch.tag=="NOTE":
                    segments.append(f"⟦{volume}-{note_numbers[ch]}⟧")
                    pending.append(ch)
                elif ch.tag in ("TABLE","P"):
                    flush()
                    visit(ch,output)
                elif ch.tag in ("HI","ABBR","Q"):
                    delimiters={"HI":("\ue000","\ue001"), "Q":("\ue002","\ue003")}.get(ch.tag,("",""))
                    segments.append(delimiters[0])
                    mixed(ch)
                    segments.append(delimiters[1])
                else:
                    raise ValueError((ch.tag,ch.sourceline))
                segments.append(ch.tail or "")
        mixed(el)
        flush()

    if volume==1:
        visit(text.find("FRONT/DIV1[@TYPE='introduction']"),blocks)
    visit(text.find("BODY"),blocks)
    assert len(notes)==len(note_numbers)
    # The book-I subtitle is separately tagged as ordinary text in the TCP file.
    if volume==1:
        ix=next(i for i,b in enumerate(blocks) if b.get("text")=="BOOK I.")
        subtitle=blocks.pop(ix+1)
        blocks[ix]["styledText"] = blocks[ix].get("styledText",blocks[ix]["text"]) + " " + subtitle.get("styledText",subtitle["text"])
        blocks[ix]["text"] += " " + subtitle["text"]
    return blocks,toc_targets


def contents(doc, targets):
    items=[]
    for node in doc.xpath('//FRONT/DIV1[@TYPE="table of contents"]//ITEM'):
        title=normalize("".join(node.xpath('./text() | ./*[not(self::LIST)]//text()')))
        if not title:
            continue
        title=re.sub(r"\s*(?:—\s*)?(?:Page\s+)?(?:\d+|ibid\.)\s*$","",title,flags=re.I)
        title=title.replace("BOOK 1.","BOOK I.").replace("CHAP.I.","CHAP. I.")
        items.append(dict(text=title, depth=len(node.xpath("ancestor::LIST"))-1))
    eligible=[]
    for b in targets:
        t=b["text"]
        if t.startswith(("Prices of the Quarter","ART. I.","ART. II.","ART. III.","Of the publick Works and Institutions","Of Taxes.")):
            continue
        eligible.append(b["id"])
        if t.startswith("ARTICLE I. Taxes upon Rent."):
            eligible.append(b["id"])
    assert len(items)==len(eligible),(len(items),len(eligible))
    for i,dest in zip(items,eligible,strict=True):
        i["target"]=dest
    return items


def render_block(b):
    kind=b["kind"]
    ident=b['id']
    if kind=="note":
        content="\n".join(render_block(sub) for sub in b['blocks'])
        return f'<aside id="{ident}"><a href="#ref-{ident}">{escape(b["mark"])}</a>{content}</aside>'
    if kind=="table":
        body=[]
        for cells in b["rows"]:
            line=[]
            for c in cells:
                tag="th" if c["label"] else "td"
                attrs="".join(f' {key}="{c[field]}"' for key,field in [('rowspan','rows'),('colspan','cols')] if c[field]>1)
                line.append(f'<{tag}{attrs}>{escape(c["value"])}</{tag}>')
            body.append('<tr>'+''.join(line)+'</tr>')
        return f'<div class="table"><table id="{ident}">'+''.join(body)+'</table></div>'
    value=escape(b.get("styledText",b["text"]))
    for char, markup in zip("\ue000\ue001\ue002\ue003", ("<i>","</i>",'<span class="quotation">',"</span>")):
        value=value.replace(char,markup)
    value=re.sub(r'⟦(\d+-\d+)⟧', lambda m:f'<sup><a id="ref-note-{m[1]}" href="#note-{m[1]}">{MARKS[m[1]]}</a></sup>',value)
    tag="h2" if kind=="heading" and b["text"].startswith("BOOK") else "h3" if kind=="heading" else "p"
    return f'<{tag} id="{ident}">{value}</{tag}>'


MARKS={}


def build():
    first,c1=prepare(1)
    second,c2=prepare(2)
    b1,h1=collect(first,1)
    b2,h2=collect(second,2)
    blocks=b1+b2
    nav=contents(first,h1+h2)
    for b in blocks:
        if b['kind']=="note":
            MARKS[b['id'][5:]]=b['mark']
    original_title=first.find(".//FRONT/DIV1")
    attribution=inner(original_title.findall("P")[1])
    imprint=inner(original_title.findall("P")[-1])
    front=["An Inquiry into the Nature and Causes of the Wealth of Nations.",attribution,imprint]
    links="\n".join(f'<li style="margin-left:{i["depth"]}em"><a href="#{i["target"]}">{escape(i["text"])}</a></li>' for i in nav)
    css="""body{margin:0 auto;max-width:48rem;padding:2rem 1.5rem 6rem;font:1.12rem/1.62 Georgia,serif;color:#29251f;background:#fffefa}
header,section.front{text-align:center;padding:5rem 0}h1,h2,h3{line-height:1.32}h2{margin-top:3em}h3{margin-top:2em}
nav ul{padding-left:0;list-style:none}nav li{line-height:1.45;margin:.36em 0}a{color:#593e22}
aside{border-left:2px solid #aa947a;padding-left:1em;font-size:.9em}aside>p:first-of-type{display:inline}
aside>a{margin-right:.4em}.table{overflow:auto;margin:1.5em 0}table{border-collapse:collapse;font-size:.9em}
td,th{padding:.25em .45em;border:1px solid #d8d1c4;text-align:left}th{font-weight:normal;background:#f4f0e7}
sup{line-height:0}@media print{header,.front,nav{break-after:page}h2,h3{break-after:avoid}tr{break-inside:avoid}}"""
    output='<!doctype html>\n<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Wealth of Nations · 1776</title><style>'+css+'</style><body>'
    output+='<header><h1>The Wealth of Nations</h1></header><section class="front"><h2>An Inquiry<br>into the Nature and Causes<br>of the Wealth of Nations.</h2>'
    output+=f'<p>{escape(attribution)}</p><p>{escape(imprint)}</p></section><nav aria-label="Contents"><h2>Contents</h2><ul>{links}</ul></nav><main>\n'
    output+='\n'.join(render_block(b) for b in blocks)+'</main></body></html>\n'
    dom=html.fromstring(output)
    ids=dom.xpath('//@id')
    assert len(ids)==len(set(ids)), [k for k,v in Counter(ids).items() if v>1]
    assert all(a[1:] in set(ids) for a in dom.xpath('//@href'))
    assert len(dom.xpath('//table'))==19 and len(dom.xpath('//aside'))==36
    assert dom.xpath('//main/*[last()]')[0].text=="FINIS."
    SOURCE.write_text(output,encoding="utf-8",newline="\n")
    save_json(WORK/"english-structure.json",dict(title=TITLE,frontispiece=front,contents=nav,blocks=blocks))
    scans=("359cee16575f59cd7aff3259e39c88781470fbc67d0d7ba3677e82fcebb8ec4e",
           "2779debf3d3297d02203975f7432a9cb61a70be1883ff9514745e7f346b45071")
    save_json(WORK/"source-review.json",dict(sourceSha256=sha256(SOURCE.read_bytes()).hexdigest(),repairs=c1+c2,
        secondCopyChecks=[
            dict(volume=1,page=323,reading="1674, £3 8s. 8d. The pence digit is faint in both impressions.",archive="https://archive.org/details/inquiryintonatur01smit_2"),
            dict(volume=2,pages=[148,533],archive="https://archive.org/details/inquiryintonatur02smit_3")],
        volumes=[dict(xmlSha256=h,archive=f"https://archive.org/details/inquiryintonatur0{v}smit_0",
                      scanPdfSha256=scans[v-1], tcp=f"https://github.com/Text-Creation-Partnership/ECCO-TCP/blob/master/ecco_all/ecco/XML/xml-200609/K077848.00{v}.xml",
                      tableFolios=list(range(317,326)) if v==1 else [67,68,509,555],
                      footnoteFolios=sorted({b["page"] for b in group if b["kind"]=="note"} | ({68} if v==2 else set())))
                for v,(h,group) in enumerate(zip(XML_HASHES,(b1,b2)),1)],contents=len(nav),footnotes=36,tables=19,
        tableRows=len(dom.xpath('//tr')),tableCells=len(dom.xpath('//td|//th'))))
    print(SOURCE,len(nav),"contents entries,",len(blocks),"body blocks")


if __name__=="__main__":
    build()
