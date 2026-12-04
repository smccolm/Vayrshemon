"""Typeset a Letter comparison using neutral 600-dpi plates from the saved faces."""
from io import BytesIO

import pymupdf as fitz
import numpy as np
from PIL import Image


def print_comparison(directory, faces, graphite, title, trial=3):
    dpi = 600
    names = ["03  Black Steel", "04  Charcoal Etching"] if trial==4 else ["02  Gunmetal", "03  Black Steel"]
    pdf = fitz.open()
    page = pdf.new_page(width=612, height=792)

    def label(x,y,s,pt=11,serif=False,right=False):
        font = "tiro" if serif else "helv"
        if right:
            x -= fitz.get_text_length(s,fontname=font,fontsize=pt)
        page.insert_text((x,y),s,fontname=font,fontsize=pt,color=(.16,))

    def rule(y):
        page.draw_line((42,y),(570,y),color=(.70,),width=.45)

    def setting(face, s, size, x, baseline, tonal=True):
        ppem = round(size*dpi/72)
        im, asc = face.setting(s, ppem, tonal)
        gray = Image.new("L",im.size,255)
        gray.paste(im.convert("L"),mask=im.getchannel("A"))
        pitch = size/ppem
        rect = fitz.Rect(x-gray.width*pitch/2,baseline-asc*pitch,
                         x+gray.width*pitch/2,baseline+(gray.height-asc)*pitch)
        stream = BytesIO()
        gray.save(stream,format="PNG")
        page.insert_image(rect,stream=stream.getvalue())
        return im

    label(42,43,"The Wealth of Nations",25,True)
    label(570,42,"Engraved title proof",10,right=True)
    rule(61)
    means = []
    for i, face in enumerate(faces):
        y = 89+i*110
        label(42,y,names[i],17,True)
        label(570,y-1,"87 pt   /   grayscale",10,right=True)
        im = setting(face,title,87,306,y+48)
        a = np.asarray(im.getchannel("A"))
        means.append(round(float(np.asarray(im.convert("L"))[a>250].mean()),2))
    ref,_ = graphite.setting(title,725)
    mean01 = float(np.asarray(ref.convert("L"))[np.asarray(ref.getchannel("A"))>250].mean())
    if trial==3 and not (means[1] < means[0] and abs(means[1]-mean01) < abs(means[0]-mean01)):
        raise ValueError("Trial 03 did not approach the graphite reference at print size")
    rule(283)
    label(42,309,"Curve detail",17,True)
    label(570,308,"174 pt   /   twice title size",10,right=True)
    for i, face in enumerate(faces):
        shift = i*271
        label(42+shift,335,names[i],11)
        samples = ("P","á","m","’") if trial==4 else ("P","n","u","Û")
        for ch, x in zip(samples,(83,147,202,258)):
            setting(face,ch,174,x+shift,423)
    page.draw_line((306,330),(306,463),color=(.83,),width=.4)
    rule(479)
    label(42,507,"Single ink",17,True)
    label(570,506,"87 pt   /   black ink and paper",10,right=True)
    for i, face in enumerate(faces):
        y = 535+i*98
        label(42,y,names[i],11)
        setting(face,title,87,306,y+46,False)
    rule(728)
    label(42,756,"Print at 100% on US Letter.",10)
    page.draw_line((498,752),(570,752),color=(0,),width=.65)
    for x in (498,570):
        page.draw_line((x,748),(x,756),color=(0,),width=.65)
    label(534,768,"1 inch",8,right=True)
    stem = f"Thimfora Engraved {trial-1:02} and {trial:02} - Comparison"
    target = directory / (stem+".pdf")
    pdf.set_metadata({"title":stem+" - Actual-size print proof"})
    pdf.save(target,garbage=4,deflate=True,no_new_id=True)
    pdf.close()
    with fitz.open(target) as reopened:
        page = reopened[0]
        assert page.rect == fitz.Rect(0,0,612,792) and len(reopened)==1
        assert all(im["colorspace"]==1 for im in page.get_image_info())
        assert page.get_text().count("87 pt") == 3
        pix = page.get_pixmap(matrix=fitz.Matrix(2.5,2.5),clip=fitz.Rect(0,0,612,478),
                              colorspace=fitz.csGRAY,alpha=False)
        pix.set_dpi(180,180)
        pix.save(directory / (stem+".png"))
    return dict(comparison=stem+".png", letterPrintProof=target.name,
                titlePoints=87, titleRenderDpi=dpi, detailPoints=174,
                meanGrayInOpaqueTitleAt87pt={"01":round(mean01,2),f"{trial-1:02}":means[0],f"{trial:02}":means[1]})
