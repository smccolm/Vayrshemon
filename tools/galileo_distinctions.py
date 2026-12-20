"""Occurrence-level choices for recurring ambiguities in Galileo's literary register."""
from tools.galileo_review import CACHE, load, material, digest, database, known, process
from tools.galileo_source import inventory
from tools.galileo_sense_review import select

# Each option states a denotation. The first can leave a contextually appropriate old construction intact.
CHOICES={
    "sphere":[("gal_phy_geometric_sphere","a sphere as a geometrical figure, especially its tangency, shape, centre or surface in a demonstration"),
              ("gal_phy_material_globe","a round physical globe, Earth as a body, the solar globe, a model globe or an actual ball"),("gal_phy_celestial_sphere","a celestial shell or sphere of a planet, the Moon or the fixed stars, including the highest heavenly sphere"),
              ("gal_phy_annual_orb","the Great or Grand Orb of the Earth's annual circuit, including its extent relative to the fixed stars"),
              ("gal_phy_orbital_path","the orbital circuit of a moving body or planet, rather than an enclosing shell"),(None,"a figurative domain of activity or influence")],
    "still":[(None,"still, yet, continuing or persisting despite change or an expectation to the contrary"),
             ("gal_phy_at_rest","at physical rest, remaining motionless or keeping still in a place"),("quiet","silent, quiet or undisturbed")],
    "space":[(None,"free room, capacity or space available for something"),("gal_phy_region","a spatial region occupied by something, or an expanse of the physical medium"),("gal_phy_physical_distance","the spatial interval between positions, the length or distance traversed"),("gal_phy_temporal_interval","the time occupied or elapsed between events"),("math_area","the surface area occupied by a figure")],
    "milton_equinoctial":[("gal_phy_equinoctial_circle","the celestial equator, the great circle in the sky used in determining star positions"),("gal_phy_equator","the Earth's equator or the place on Earth beneath the celestial equator"),("gal_phy_equator:g","equatorial, qualifying a circle or a direction"),("gal_phy_equinox","the occasion or season of the equinox")],
    "weigh":[("balance:psv","held suspended or balanced in equilibrium"),("gal_phy_hold_level","two points at the same height"),("gal_phy_rock_back_forth","swing or oscillate to either side")],
    "decline_fortune":[("gal_phy_tilt:ev","slope or inclination of a plane or line"),("gal_phy_angular_declination","angular position or departure of a celestial body north or south of the celestial equator"),("gal_phy_deflection","deviation from an initial direction or path"),(None,"a lowering, decline or fall in a figurative sense")],
    "milton_interpose":[(None,"interrupt a speaker or interject a remark"),("math_intervene","lie between two positions, imagined degrees or endpoints"),("interfere","intervene in an affair or in an act of perception or judgment"),("place between","put a body or an obstacle between two things")],
    "gal_sense_erection_nbeadibif":[("gal_phy_upright_direction","the direction pointing upwards, or a body's upright orientation"),("build:ev","the construction or raising of buildings")],
    "besides":[(None,"in addition, moreover, apart from the items stated"),("gal_phy_beside","at the side of, outside or past something in space")],
    "kjv_depth":[("gal_phy_physical_depth","physical depth, distance beneath a surface or into a substance"),("deep:ev","figurative depth of thought or argument"),(None,"the depths of the sea or a deep region")],
    "math_directly":[(None,"without an intermediate inference or step"),("by_a_straight_path","in a straight line, directly from one place to another"),("immediately","at once, without delay")],
    "math_translation":[("linguistic_translation","rendering a text or phrase in another language"),("gal_phy_local_motion","physical motion of a body from one place to another"),(None,"a mathematical translation or displacement of coordinates")],
    "glass":[(None,"glass as a material, or a drinking vessel made of glass"),("kjv_mirror","a mirror or looking glass that reflects light"),("gal_phy_perspective","a telescope or perspective glass for viewing distant objects"),("gal_phy_optical_lens","an optical lens or magnifier rather than an entire telescope")],
    "reflection":[(None,"a reflected image visible in a mirror or water"),("gal_phy_returned_light","light returned by a surface, or its return towards the observer"),("consideration","thought, reflection or considered judgment"),("echo","a reflected sound")],
    "soldier_rally_pole":[("gal_phy_spherical_pole","a pole of a sphere's axis or a circle on a sphere, including solar and ecliptic poles"),("gal_phy_terrestrial_pole","a pole on the turning Earth"),("gal_phy_celestial_pole","a celestial pole of the apparent daily rotation of the sky"),("gal_phy_magnetic_pole","one of the two poles of a lodestone or magnet"),(None,"a physical pole, rod, spar or staff")],
    "body":[(None,"the living or dead body of a person or animal"),("gal_phy_natural_body","a physical body or material object, including a celestial body or bulk of matter"),("gal_phy_geometric_body","a three-dimensional figure or solid in geometry"),("assembly","a corporate body or organized group of people")],
    "grant":[(None,"give something requested, bestow a power, wish, privilege or favor"),("gal_phy_consent","allow or concede a point, argument or hypothesis in discussion")],
    "right":[(None,"a right, entitlement, claim"),("straight","straight or rectilinear, as a motion or line"),("right_hand_side","on the right-hand side"),("correct","correct, proper, truly so")],
    "rest":[(None,"rest oneself, take one's ease"),("gal_phy_stillness","being or remaining motionless"),("remainder","the others or the remainder"),("remain","remain to be done, or depend / rest upon")],
    "heaven":[(None,"divine realm, God or the blessed hereafter"),("gal_phy_heavens","the sky or celestial heavens considered physically")],
    "place":[(None,"put or position something, a verb"),("gal_phy_region","a place, site or location"),("passage","a place in a text"),("rank","position of rank or precedence")],
    "point":[(None,"indicate, point out or aim"),("math_point","geometric point, position or vertex"),("tip","extremity or sharp point"),("matter","the matter at issue, a point of discussion"),("instant","a point in time")],
    "light":[(None,"visible light, radiance or illumination"),("light_weight","light as opposed to heavy"),("gal_phy_luminous","bright or giving light"),("enlighten","enlighten or make clear")],
    "light_weight":[(None,"light in physical weight"),("light","light, radiance or illumination"),("gal_phy_luminous","bright or giving light")],
    "math_position":[(None,"physical location or relative placement"),("gal_phy_dispute_position","a thesis, opinion or position maintained in argument"),("posture","posture or arrangement of a body")],
    "math_obscure":[(None,"make something hard to understand"),("dark","dark, unilluminated"),("darken","make dark, eclipse or block the light"),("unclear","not clear to the understanding")],
    "gal_sense_inclined_aabcjcbci":[(None,"disposed, willing or naturally tending"),("gal_phy_tilted","at a slant or making an angle with another surface or direction")],
    "gal_sense_acute_aaaaeehga":[("keen","keen or perceptive in intellect"),("gal_phy_acute_angle","of an angle, less than a right angle"),("sharp","having a sharp point")],
    "math_odd":[("peculiar","unusual, peculiar or distinctive"),("curious","inquisitive or curious"),("math_odd","mathematically odd, not divisible by two")],
    "earth":[(None,"earth or ground, world as we inhabit it"),("gal_phy_planet_earth","the Earth as a globe or a planet in the world system"),("soil","soil, earth as material"),("gal_phy_earth_element","earth as one of the four traditional elements")],
    "unta_cardinal_b_over_b":[(None,"one as an actual count, one side or one member of a pair"),("one","a person, someone or anybody, indefinite personal pronoun"),("same","one and the same, identical"),("gal_phy_anaphor","one standing for a previously named thing, as in the greater one")],
    "reason":[(None,"reason, rational faculty, or explanatory ground"),("gal_phy_argument","an argument offered for or against a conclusion"),("ratio","ratio or proportion of quantities"),("reason_through","to reason, argue or infer")],
    "conceit":[(None,"witty or ingenious fancy"),("idea","an idea, conception or supposition"),("conceive","verb, to form a conception or believe"),("esteem","one's estimation or opinion of someone")],
    "passion":[(None,"strong emotion or anger"),("gal_phy_affection","a property, affection or change undergone by a body")],
    "suffer":[(None,"experience hurt, distress or loss"),("allow","allow, permit or let"),("undergo","undergo an action or change")],
    "math_degree":[(None,"a degree in a mathematical structure or polynomial"),("dam_degree","angular degree"),("extent","degree of intensity, extent or amount")],
    "milton_degree":[(None,"degree of intensity, grade or rank"),("dam_degree","one of the 360 degrees of a circle")],
    "dam_degree":[(None,"degree of angle or a geographical coordinate"),("milton_degree","grade, degree of intensity or amount")],
    "kind":[(None,"a type, class or species"),("kindly","kindly or benevolent in disposition")],
    "math_range":[(None,"an extent or range of permitted values"),("gal_phy_path","the path, flight or distance traveled by an object"),("arrange","to range, set or arrange in order")],
    "math_maintain":[(None,"sustain, preserve or keep a condition"),("gal_phy_thesis_defend","maintain or defend a thesis"),("gal_phy_proponent","a maintainer, a person who upholds a view")],
    "milton_longitude":[(None,"geographic or celestial longitude"),("length","length or extent along an object")],
    "dam_latitude":[(None,"geographic or celestial latitude"),("breadth","breadth or width of an object"),("scope","latitude as figurative scope or leeway")],
    "math_plane":[("gal_phy_physical_plane","a flat material or geometrical surface"),("flat","flat or level, adjective"),("plain","plain, evident or easy to understand")],
    "math_apparent":[("gal_phy_apparent","what appears or is seen from a given point of view"),("evident","manifest or obvious to the understanding")],
    "gal_sense_moveable_aabfcdhce":[(None,"movable as an adjective, able to move or be moved"),("gal_phy_moving_body","the movable, a physical body under discussion as the subject of motion")],
    "gal_sense_terminator_nbaaheddj":[("gal_phy_terminator","line separating light and darkness"),("boundary","outline or terminating line of a figure")],
    "math_cycle":[("gal_phy_period","recurring period of astronomical motion or tides"),("end","a period, conclusion or end"),("gal_phy_duration","a span of time")],
    "gal_sense_situation_nbdjchdid":[(None,"a situation or state of affairs"),("gal_phy_region","the position or place of a body")],
}


def rows():
    us,lex=material()
    src={r['line']:r['source'] for r in inventory()}
    w=load(CACHE/'source-slot-witnesses.json.gz')
    for u in us:
        s=src[u['sourceLine']]
        for i,(tok,a,b,*_) in enumerate(w.get(u['id'],[]),1):
            k=tok.split(':')[0]
            if k not in CHOICES:continue
            if k=="weigh" and not s[a:b].lower().startswith("librat"):continue
            if k=="decline_fortune" and not s[a:b].lower().startswith("declination"):continue
            if k.startswith("unta_") and s[a:b].lower()!="one":continue
            ctxt=s[max(0,a-100):a]+"⟦"+s[a:b]+"⟧"+s[b:b+105]
            opts=CHOICES[k]
            item=[ctxt,[meaning for target,meaning in opts]]
            yield u['id'],i,k,item


if __name__=='__main__':
    process("authored_distinctions",[(digest(v),v) for _,_,_,v in rows()],select,10,12)
