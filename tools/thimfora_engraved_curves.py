"""Trial 03 optical corrections to named interior quadratic arcs, in font units."""
from copy import deepcopy


# Each run starts at a point in the registered Thimfora 80 outline. Adjacent
# off-curve handles travel with their on-curve points for a smooth transition.
# The outer extrema, open pen terminals, and inter-letter clearances stay fixed.
INNER_ARCS = {
    # Alphas: reinforce the returning lower curve and the cap of the bowl.
    "A": [(16, [(1,3),(2,8),(2,10),(0,10),(-3,7),(-3,3)]),
          (25, [(-2,-2),(-2,-6),(0,-10),(0,-10),(2,-10),(3,-5),(2,-2)])],
    "a": [(17, [(1,3),(2,6),(1,9),(0,9),(0,9),(-3,5),(-2,1)]),
          (25, [(-2,-3),(-2,-6),(0,-7),(0,-7),(1,-7),(2,-4)])],
    # The upper shoulder of Maxima P and the entering arc of its Minima.
    "P": [(18, [(-2,0),(-3,-3),(-2,-7),(0,-9),(0,-9),(4,-6),(3,-3)])],
    "p": [(29, [(-1,-2),(-1,-6),(0,-8),(0,-8),(3,-7),(6,-5),(8,-2),
                 (8,0),(7,2),(4,4),(2,3)])],
    # Upper heads and descending bowls of the two N forms.
    "N": [(22, [(3,0),(5,4),(4,9),(0,11),(0,11),(-4,6),(-3,1)]),
          (38, [(-2,0),(-5,-3),(-3,-8),(0,-10),(0,-10),(4,-6),(3,-1)])],
    "n": [(24, [(3,0),(6,3),(3,9),(0,10),(0,10),(-3,7),(-3,4)]),
          (40, [(-3,-1),(-6,0),(-6,-1),(-4,-5),(-2,-8),(0,-9),
                (0,-9),(1,-9),(4,-5),(2,-2)])],
    # Keep the tips of the curled returns sharp while giving their bellies ink.
    "i": [(38, [(3,0),(5,2),(4,5),(2,9),(0,10),(0,10),(-2,8),(-3,4),(-2,1)])],
    "u": [(22, [(0,-4),(0,-8),(0,-8),(6,-4),(9,0),(8,1),(6,3),(4,3),(1,1)])],
    "Idieresis": [(25, [(3,0),(6,3),(4,9),(0,11),(0,11),(-4,5),(-3,0)]),
                  (62, [(-2,-3),(-2,-7),(0,-9),(0,-9),(3,-6),(4,-3)])],
    # Sh: add weight at the shallow crown; keep the small circular eye open.
    "Uacute": [(18, [(-1,0),(-3,-2),(-3,-6),(-1,-10),(0,-11),
                     (1,-10),(3,-6),(3,-2),(1,0)])],
    "Ucircumflex": [(20, [(0,8),(-1,8),(-3,4),(-3,0),(-3,-4),(-1,-8),
                         (0,-8),(1,-8),(3,-4),(3,0),(3,4),(1,8)])],
}


CHARCOAL_EDGES = {
    "P": [(23, [(2,0),(4,0),(7,0),(8,0),(8,0),(6,1),(4,2),(1,1)])],
    "f": [(25, [(-1,0),(-3,0),(-4,0),(-4,0),(-4,-1),(-2,-4),
                 (0,-4),(1,-4),(2,-2),(1,0)])],
    "multiply": [(16, [(-1,-2),(-1,-4),(0,-5),(0,-5),(1,-4),(3,-2),(4,-1),
                        (5,0),(5,1),(4,2),(2,2),(1,1)]),
                 (50, [(-1,-2),(-1,-4),(0,-5),(0,-5),(1,-4),(3,-2),(4,-1),
                        (5,0),(5,1),(4,2),(2,2),(1,1)])],
    "ccedilla": [(13, [(0,-3),(0,-5),(1,-5),(6,-3),(7,0),(7,1),(4,4),
                       (0,5),(0,5),(-1,2)])],
}


# On nefron the inward-facing edge of each right-hand bowl runs through
# a vertical tangent. Move both its handles with it and taper into the waist.
NEFRON_RIGHT_BOWLS = [
    (26, [(0,2),(0,3),(0,3),(-4,5),(-10,5),(-16,2),(-16,0),(-16,-2),(-7,-4)]),
    (37, [(-2,0),(-5,0),(-8,-1),(-19,-2),(-16,-1),(-16,0),(-12,-3),
          (-8,-5),(-3,-6),(0,-6),(0,-6),(0,-2)]),
]


# Widen the outer shoulder from the crown to the waist. The two vertical
# handles move with the extreme point. The last handle retains the original
# tangent into the waist; the first retains the horizontal crown tangent.
NEFRON_UPPER_OUTSIDE = (61, [(5,0),(10,1),(15,3),(16,1),(16,0),(16,7),(4,3)])


def corrected_glyph(glyph, name, trial):
    result = deepcopy(glyph)
    arcs = list(INNER_ARCS.get(name, ()))
    if trial >= 4:
        arcs.extend(CHARCOAL_EDGES.get(name, ()))
    if trial == 5 and name == "n":
        arcs.extend(NEFRON_RIGHT_BOWLS)
    if trial == 6 and name == "n":
        arcs.extend([NEFRON_RIGHT_BOWLS[0], NEFRON_UPPER_OUTSIDE])
    for start, deltas in arcs:
        for i, (dx, dy) in enumerate(deltas, start):
            x, y = result.coordinates[i]
            result.coordinates[i] = x+dx, y+dy
    return result
