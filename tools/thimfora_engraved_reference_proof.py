"""Matched-cap-height proof using the original transparent Dampier lettering."""
import hashlib
import json

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from thimfora_engraved import ROOT, print_silhouettes, path_for
from thimfora_engraved_curves import CHARCOAL_EDGES
from thimfora_engraved_charcoal import REFERENCE


def reference_proof(directory, previous, engraved):
    ref = Image.open(REFERENCE).convert("LA")
    ledger = ROOT / "Saves/A New Voyage Round the World - Four-Column Progressive Edition/Working/ledger.json"
    title = json.loads(ledger.read_text(encoding="utf8"))["units"][0]
    assert title["source"].startswith("A New Voyage")
    opening = title["text"].split()[0]
    paper = Image.new("L",ref.size,255)
    paper.paste(ref.getchannel("L"),mask=ref.getchannel("A"))
    crop = paper.crop((186,296,684,461)).resize((1494,495),Image.Resampling.LANCZOS)
    proof = Image.new("L",(1650,1150),255)
    draw = ImageDraw.Draw(proof)
    heading = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",39)
    label = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",23)
    draw.text((65,24),"Voyage reference",font=heading,fill=29)
    draw.text((1585,37),"Original PNG at 3× on white",anchor="rt",font=label,fill=74)
    proof.paste(crop,(50,72))
    draw.line((65,570,1585,570),fill=181,width=2)
    draw.text((65,593),"04   Charcoal Etching",font=heading,fill=29)
    draw.text((1585,606),"Same opening word and capital height",anchor="rt",font=label,fill=74)
    im,asc = engraved.setting(opening,806)
    proof.paste(im.convert("L"),(68,656+324-asc),mask=im.getchannel("A"))
    filename = "Voyage Reference and Trial 04 - Enlarged Detail.png"
    proof.save(directory / filename,dpi=(180,180))

    # Use the withheld opening capital to compare *interior tone*, not spacing
    # or invented outline accuracy. Resize bounding boxes, then sample only
    # pixels opaque in both images. Record the limits of that registration.
    cap = np.asarray(ref.crop((192,301,298,409)))
    measurements = {}
    for design, tag in ((previous,"03"),(engraved,"04")):
        stamp,_ = design.setting("P",269)
        yy,xx = np.where(np.asarray(stamp.getchannel("A"))>160)
        stamp = stamp.crop((xx.min(),yy.min(),xx.max()+1,yy.max()+1))
        stamp = stamp.resize((106,108),Image.Resampling.BICUBIC)
        mask = (cap[:,:,1]>250) & (np.asarray(stamp.getchannel("A"))>250)
        source = cap[:,:,0][mask].astype(float)
        model = np.asarray(stamp.convert("L"))[mask].astype(float)
        measurements[tag] = dict(meanAbsoluteGrayDifference=round(float(abs(source-model).mean()),2),
                                 correlation=round(float(np.corrcoef(source,model)[0,1]),3),
                                 sharedOpaquePixels=int(mask.sum()))
    if measurements["04"]["meanAbsoluteGrayDifference"] >= measurements["03"]["meanAbsoluteGrayDifference"]:
        raise ValueError("The new opening capital does not approach the reference tonal pattern")
    gaps = {}
    for size in (269,725):
        m,_ = engraved.setting("m",size)
        _,labels,stats,_ = cv2.connectedComponentsWithStats((np.asarray(m.getchannel("A"))>150).astype(np.uint8))
        objects = sorted(range(1,len(stats)),key=lambda i:stats[i,4],reverse=True)
        if len(objects)!=2:
            raise ValueError("Memom dot or body is joined or split")
        distances = cv2.distanceTransform((labels!=objects[0]).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        gaps[str(size)] = round(float(distances[labels==objects[1]].min()),2)
    old = print_silhouettes(3).getGlyphSet()
    new = print_silhouettes(4).getGlyphSet()
    area = {n:round(100*(path_for(new,n).area/path_for(old,n).area-1),2) for n in CHARCOAL_EDGES}
    return dict(referenceZoom=filename,referenceSource=REFERENCE.name,
                referenceSha256=hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
                enlargedNativeText=opening, referenceCrop=[186,296,684,461], referenceEnlargement=3,
                referenceStudy="Opening word excluded from estimating the directional tone table.",
                registeredOpeningCapitalTone=measurements,memomDotToBodyPixelCenterDistanceByPpem=gaps,
                additionalInkAreaPercentFrom03=area)
