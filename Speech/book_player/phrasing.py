"""Performance directions for the pinned Paradise Lost edition, indexed by native word."""

LIGHT = frozenset("""and or in with from that of by as on for which this now who at nor if
                     whom through than into about whose until to while""".split())

# Each point names one occurrence. The first two values are scaled together
# across these readings in direction(). The third is a vowel duration factor.
READINGS = {
    "pl.00009.004": (
        "Follow the poem into the action. Hasten towards Satan, fall through Hell into the verb, "
        "and leave the account open.",
        {1:(1.3,.06,1.04),2:(.4,-.03,.94),3:(1.8,.10,1.12),4:(.6,.01,.92),
         5:(1.2,.04,.95),6:(2.2,.14,1.18),8:(.6,.02,1.04),10:(-1.9,.05,1.16),
         11:(-.6,-.08,.82),12:(-1.3,-.04,1.03),13:(.75,-.05,.97)}),
    "pl.00011.001": (
        "Begin low with humanity. Let disobedience and the fruit come forward. Pass through the "
        "connectives, darken on death, then let the cost become ours.",
        {0:(-.9,-.04,1.03),1:(1.55,.12,1.18),4:(.7,.02,1.04),5:(1.95,.11,1.16),
         8:(1.2,.04,1.08),9:(.4,.02,1.06),10:(-.6,-.04,.97),12:(-2.15,.10,1.27),
         14:(.4,.01,.95),15:(-1.45,-.10,1.22),16:(-.65,-.06,1.03)}),
    "pl.00014.001": (
        "Stay with the loss of Eden. Let the promise of restoration lift us towards the call to the Muse.",
        {0:(-1.6,-.08,1.14),3:(.45,0,1.04),4:(1.25,.06,1.09),5:(1.6,.1,1.08),
         7:(.4,.01,1),9:(1.7,.08,1.13),10:(1,.01,1.04),11:(1.55,.04,1.07)}),
    "pl.00016.001": (
        "Now address the Muse directly. Open the voice on the call, recede into the story of the shepherd.",
        {0:(2.7,.17,1.23),1:(1.4,.07,1.03),2:(2.25,.14,1.22),4:(.5,.04,1.03),
         6:(1.45,.06,1.07),7:(.25,0,1),10:(-.85,.03,1.12),11:(.8,.02,1),
         13:(.65,.04,1.07),15:(1.2,.04,1.08),16:(-.25,-.06,.98)}),
    "pl.00019.001": (
        "Let heaven and earth rise out of chaos. Turn to Zion, following the sound of the brook.",
        {0:(-.65,-.03,1.1),3:(1.8,.08,1.09),5:(.5,.06,1.08),6:(-1.5,.04,1.12),
         8:(1.65,.11,1.14),11:(1.2,.06,1.08),13:(.6,-.01,1.1),15:(.7,.02,1),
         16:(1.25,.05,1.05),19:(-.55,-.08,1.08),20:(.15,-.04,1.03),22:(1.05,.04,1.1)}),
    "pl.00023.001": (
        "Return to the request for help. Reach up at flight and soaring. Resolve the invocation "
        "only after the last ambition is spoken.",
        {2:(1.35,.09,1.12),3:(.85,.06,1.02),4:(1.45,.09,1.15),6:(.15,.05,1.1),
         10:(1.15,.06,1.04),12:(.5,.05,1.03),13:(1.4,.08,1.04),15:(2.55,.16,1.19),
         16:(.85,.07,1.07),19:(1.05,.02,1.05),21:(.75,.02,1.05),23:(-.4,-.02,1.1),
         25:(-1.15,-.08,1.07),26:(-2,-.13,1.08)}),
    "pl.03342.001": (
        "Eve turns from formal obedience to private delight. Address Nel closely. Linger on time. "
        "Let each ol widen the thought, then come to rest with the person she loves.",
        {3:(.85,.02,1.1),5:(.45,.01,1.06),8:(1.05,.05,1.13),10:(.65,.01,1.1),
         13:(1.2,.05,1.1),15:(-.45,-.04,1.03),18:(1.1,.05,1.08),20:(.6,.01,1.02),
         23:(1.55,.04,1.13),24:(-1.4,-.08,1.2),27:(.65,.02,1.06),29:(1.1,.04,1.08),
         33:(-1,-.05,1.07),34:(-1.7,-.13,1.44),35:(.6,.02,1.0),36:(2.1,.11,1.30),
         37:(.8,-.01,.95),38:(2.0,.11,1.43),39:(1.,.04,1.05),40:(.3,-.1,1.08),
         41:(-.55,-.07,.91),42:(1.75,.09,1.28),44:(.3,-.03,1.04),45:(-1.1,-.08,1.17),
         46:(.3,.03,1.15),47:(-.9,-.12,1.38)}),
}


def direction(row, mode):
    intent,points = READINGS.get(row["key"],("Carry the thought to the last strong word.",{}))
    light = []
    for j,word in enumerate(row["words"]):
        span = word.get("glossRange")
        if span and j not in points:
            gloss = row["gloss"][slice(*span)].strip('“”"‘’.,!?:; ').casefold()
            if gloss in LIGHT:
                light.append(j)
    spec = dict(mode=mode,verse=row["kind"]=="verse",starts=row["words"][0]["sentence"])
    if mode!="joined":
        spec.update(light=light)
    if mode=="expressive":
        # Widen the contour by the same amount for each excerpt. Keep the
        # final semitones and model energy in the replayable API recipe.
        spec.update(intent=intent,accents=[dict(word=j,pitch=round(p*1.47,3),
                                                energy=round(e*1.9,3),hold=h)
                                           for j,(p,e,h) in points.items()])
        if points:
            spec["speed"] = {"pl.03342.001":.755,"pl.00009.004":.855,
                             "pl.00016.001":.835,"pl.00023.001":.80}.get(row["key"],.815)
    return spec
