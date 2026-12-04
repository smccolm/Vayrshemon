"""Read the original Illustrator cubics and their Photoshop handle-link flags."""
import io
import math
import zlib

from psd_tools import PSDImage
from psd_tools.psd.vector import ClosedKnotLinked, ClosedPath, Path
from pypdf import PdfReader


def read_minima(inputs, stem, path_name, contour_sizes, bearing):
    illustrator = inputs / "Illustrator Paths" / f"Minima_{stem}.ai"
    private = PdfReader(illustrator).pages[0]["/PieceInfo"]["/Illustrator"]["/Private"]
    blocks = b"".join(private[f"/AIPrivateData{i}"].get_data()
                      for i in range(1, private["/NumBlock"] + 1))
    stream = zlib.decompress(blocks.split(b"%AI12_CompressedData", 1)[1])
    # The glyph is a compound path in the art layer, alongside baseline guides.
    art = stream.split(b"(Lag til din skrift) Ln", 1)[1].split(b"*u", 1)[1].split(b"*U", 1)[0]
    loops = []
    for line in art.splitlines():
        fields = line.split()
        if not fields:
            continue
        op = fields[-1]
        if op == b"m":
            start = tuple(map(float, fields[:2]))
            segments = []
        elif op.lower() in (b"c", b"v", b"y"):
            values = list(map(float, fields[:-1]))
            end = tuple(values[-2:])
            first = tuple(values[:2])
            if op.lower() == b"v":
                incoming = first
                outgoing = segments[-1][2] if segments else start
            else:
                outgoing = first
                incoming = end if op.lower() == b"y" else tuple(values[2:4])
            segments.append((outgoing,incoming,end,op.islower()))
        elif op == b"f":
            if segments[-1][2] != start:
                raise ValueError("Unclosed Illustrator contour")
            loop = []
            for i, (_, incoming, p, smooth) in enumerate(segments):
                outgoing = segments[(i+1) % len(segments)][0]
                loop.append([p[0]+bearing,p[1],incoming[0]+bearing,incoming[1],
                             outgoing[0]+bearing,outgoing[1],int(smooth)])
            loops.append(loop)
    if [len(loop) for loop in loops] != contour_sizes:
        raise ValueError(f"Unexpected Illustrator outline in {illustrator.name}")

    # Illustrator preserves the cubic handles. Photoshop also records which
    # pairs the author severed even when the two handles happen to line up.
    psd = PSDImage.open(inputs / "Glyphs -Paths - Black" / f"Minima_Black_{stem}.psd")
    resource = next(r for r in psd.image_resources.values() if r.name == path_name)
    paths = [s for s in Path.read(io.BytesIO(resource.data)) if isinstance(s,ClosedPath)]
    knots = [k for s in paths for k in s]
    nodes = [node for loop in loops for node in loop]
    if len(nodes) != len(knots):
        raise ValueError(f"Unequal Illustrator and Photoshop anchor counts for {stem}")
    dx = (sum(n[0] for n in nodes)-sum(k.anchor[1]*psd.width for k in knots))/len(nodes)
    dy = (sum(n[1] for n in nodes)+sum(k.anchor[0]*psd.height for k in knots))/len(nodes)
    def registered(pair):
        y,x = pair
        return (x*psd.width+dx, dy-y*psd.height)
    for loop in loops:
        for node in loop:
            knot = min(knots, key=lambda k: math.dist(node[:2],registered(k.anchor)))
            # A contour can be traversed in either direction in the PSD.
            incoming, outgoing = min(((knot.preceding,knot.leaving),(knot.leaving,knot.preceding)),
                key=lambda pair: math.dist(node[2:4],registered(pair[0]))+math.dist(node[4:6],registered(pair[1])))
            pairs = [(node[:2],knot.anchor),(node[2:4],incoming),(node[4:6],outgoing)]
            if any(math.dist(point,registered(pair))>.002 for point,pair in pairs):
                raise ValueError(f"Illustrator and Photoshop coordinates disagree for {stem}")
            node[6] = int(node[6] and isinstance(knot,ClosedKnotLinked))
            knots.remove(knot)
    if knots:
        raise ValueError("Unmatched Photoshop knots")
    return loops
