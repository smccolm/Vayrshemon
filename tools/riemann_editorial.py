"""Apply source-bound editorial readings and vocabulary decisions to the monograph."""
from hashlib import sha256
from functools import lru_cache
import json
import re

from tools.riemann_source import WORK, ROOT

PACKAGE = ROOT / "data/language/mathematical-prose"
REVIEWS = WORK / "Editorial review" / "Chapters"

# Historical homonyms in the first edition, identified from their source
# concordances. Keep the historical meanings intact for their own manuscripts.
MATHEMATICAL_HOMONYMS = {
    "sheet_bed":"sheet_of_a_cover", "jet_black_stone":"jet_of_a_section",
    "bridle_bit":"parity_bit", "kjv_collar":"boundary_collar", "kjv_border":"border_a_matrix",
    "damat_quadrant":"degree_quadrant", "kjv_till_land":"perfectoid_tilt",
    "wood_panel":"panel_of_a_chamber", "kjv_gallery":"gallery_of_chambers",
    "kjv_loop":"closed_path", "occupy_euphemism":"occupy_a_position",
    "conversion_change":"mathematical_conversion", "omission_delay":"omission_of_an_entry",
    "freedom_state":"freedom_of_choice", "surplus_goods":"available_excess",
    "milton_concave":"concave_in_analysis", "dam_arrival":"incoming_flow",
    "milton_relax_body":"weaken", "milton_goal_turn":"objective", "milton_dictate":"determine",
}
HOMONYM_PATTERN = re.compile(r"\b(?:"+"|".join(MATHEMATICAL_HOMONYMS)+r")\b")


def initialize(register, records):
    seen = set()
    for label, roman, definition in records("editorial-terms.tsv"):
        if label in seen:
            raise ValueError(f"Duplicate editorial sense: {label}")
        seen.add(label)
        native = register.slots(roman)
        if native.casefold() in register.occupied:
            raise ValueError(f"Editorial spelling already in use: {label} ({roman})")
        key = register.add(label, native, "root", definition, "Passage-by-passage mathematical review", [])
        register.byword[label] = key


def passage_readings():
    results = {}
    for path in sorted(REVIEWS.glob("*.jsonl")):
        for line in path.read_text("utf8").splitlines():
            row = json.loads(line)
            if row["id"] in results:
                raise ValueError(f"Duplicate reviewed passage: {row['id']}")
            results[row["id"]] = row
    return results


def apply_reading(row, source, analysis):
    if sha256(source.encode("utf8")).hexdigest() != row["sourceSha256"]:
        raise ValueError(f"Reviewed passage changed in the source: {row['id']}")
    return row["analysis"]


def reviewed_definitions():
    definitions = {}
    for path in sorted((PACKAGE / "Sense review").glob("*.tsv")):
        for line in path.read_text("utf8").splitlines():
            if not line or line.startswith("#"):
                continue
            label, definition = line.split("|", 1)
            if label in definitions:
                raise ValueError(f"Repeated reviewed sense: {label}")
            definitions[label] = definition
    return definitions


@lru_cache(None)
def multiplication_readings():
    rows = (PACKAGE / "multiplication-inflections.tsv").read_text("utf8").splitlines()
    return {uid:(checksum, mood) for uid,checksum,mood in
            (row.split("|") for row in rows if row and not row.startswith("#"))}


@lru_cache(None)
def redirects():
    result = {}
    for line in (PACKAGE / "reviewed-redirects.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            label, replacement, reason = line.split("|")
            result["math_"+label] = (replacement,reason)
    return result


_CONDITIONAL = {
    "rh.0794.03": "impose:ev it:pl:g relation:pl on math_polynomial:m math_space in locke_principle math_determinant math_vector:pl on math_compact:m math_block:pl construct:psv:m math_annihilate_algebraically:can:cond:gn .",
    "rh.1204.04": "it:g math_square:psv:m math_norm not unta_cardinal_a_over_b be:can:gn .",
    "rh.1864.09": "if all those math_coefficient:pl unta_cardinal_a_over_b be:pa , no least math_nonzero:m math_term math_exist:can:cond:gn .",
    "rh.5255.09": "math_coefficient:pl math_integral_number:m be:gn , so that math_positive:m math_degree math_coefficient not math_unit be:can:gn .",
    "rh.5279.11": "some math_project:psv:m math_generator math_unit math_coefficient have:gn , because math_sum of math_multiple:pl of math_nonunit:pl not unta_cardinal_b_over_b math_modulo math_nonunit in math_local:m math_ring equal:can:gn .",
}

# Each concordance entry was checked against the analytic reading of "integral over".
INTEGRAL_OVER=set("""1508.02 1750.06 1996.02 2147.06 2161.03 2176.01 2183.02
2215.04 2227.06 2236.01 2240.04 2256.04 2258.02 2258.06 2258.08 2261.02
2261.05 2262.04 2262.13 2263.01 2265.06 2266.07 2290.05 2305.02 2305.03
2305.06 2306.03 2309.02 2309.09 2326.09 3217.07 3689.07 3698.05 3729.02
3820.10 5147.05 5249.06 5594.04 5599.02 5745.05 5747.07""".split())
INTEGRAL_MORPHISMS=set("2236.01 2256.04 2258.02 2261.02 2261.05 2262.04 2263.01 2265.06 2266.07".split())


@lru_cache(None)
def redirect_pattern():
    return re.compile(r"\b("+"|".join(sorted(redirects(),key=len,reverse=True))+r")\b((?::[a-z]+)*)")


@lru_cache(None)
def mathematical_readings():
    table={}
    for line in (PACKAGE/"mathematical-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            original, label = line.split("|")
            table[original] = "math_" + label.replace(" ","_")
    return table


@lru_cache(None)
def inherited_pattern():
    return re.compile(r"\b("+"|".join(mathematical_readings())+r")\b")


@lru_cache(None)
def sense_witnesses(filename):
    rows={}
    for line in (PACKAGE/filename).read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,start,end,reading,source_hash=line.split("|")
            rows.setdefault(uid,[]).append((int(start),int(end),reading,source_hash))
    return rows


def argument_witnesses():
    return sense_witnesses("argument-readings.tsv")


ARGUMENT_KEYS={"input":"math_argument","proof":"math_proof_argument","phase":"math_real_argument_phase"}
ARGUMENT_PATTERN=re.compile(r"\b(?:math_(?:argument|proof_argument|real_argument_phase)|argument)\b")


def prime_to_witnesses():
    return sense_witnesses("prime-to-readings.tsv")


def prime_to_readings(uid, source, offset):
    rows = prime_to_witnesses().get(uid, ())
    if not rows:
        return {}
    checksum = sha256(source.encode()).hexdigest()
    choices = {}
    for start, end, sense, witness in rows:
        if checksum != witness or source[start:end].lower() != "prime to":
            raise ValueError((uid, start, end))
        choices[offset + start] = sense
    return choices


def one_readings(uid, source, offset):
    choices = {}
    for start, end, sense, witness in sense_witnesses("one-readings.tsv").get(uid, ()):
        if sha256(source.encode()).hexdigest() != witness or source[start:end].lower() != "one":
            raise ValueError((uid, start, end))
        if sense != "number":
            choices[offset + start] = sense
    return choices


PRIMITIVE_KEYS = {
    "order":"math_element_of_full_order", "torsion":"math_point_of_exact_division_level",
    "vector":"math_primitive_lattice_vector", "saturated":"math_saturated_sublattice",
    "field":"math_field_generator", "regular":"math_regular_frobenius_label",
    "idempotent":"math_primitive_idempotent", "coproduct":"math_primitive_coproduct_class",
    "coefficients":"math_primitive_coefficient_family", "cochain":"math_cochain_primitive",
    "stable":"math_primitive_stable_evaluation", "line":"math_multiplicative_line_relation",
    "antiderivative":"math_antiderivative", "char":"math_primitive"
}
PRIMITIVE_PATTERN = re.compile(r"\b(" + "|".join(sorted(
    set(PRIMITIVE_KEYS.values()) | {"math_primitive_character"}, key=len, reverse=True)) + r")\b")


def apply_primitive_readings(uid, source, analysis):
    witnesses = sense_witnesses("primitive-readings.tsv").get(uid)
    if not witnesses:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    selections = []
    for a,b,sense,h in witnesses:
        if h != checksum or source[a:b].lower() not in ("primitive", "primitives"):
            raise ValueError((uid,a,b))
        selections.append(sense)
    if len(PRIMITIVE_PATTERN.findall(analysis)) != len(selections):
        raise ValueError((uid,selections,analysis))
    decisions = iter(selections)
    def apply(match):
        sense = next(decisions)
        if sense == "char" and match[0] == "math_primitive_character":
            return match[0]
        return PRIMITIVE_KEYS[sense]
    return PRIMITIVE_PATTERN.sub(apply, analysis)


def apply_argument_readings(uid,source,analysis):
    rows=argument_witnesses().get(uid)
    if not rows:return analysis
    checksum=sha256(source.encode()).hexdigest()
    senses=[]
    for a,b,sense,h in rows:
        if h!=checksum or source[a:b].lower() not in ("argument","arguments"):raise ValueError((uid,a,b))
        senses.append(sense)
    # These passages also say "input" explicitly, using the same native term.
    extra_input={"rh.1150.09":1,"rh.2387.12":0,"rh.2924.01":1,"rh.3960.07":0}
    if uid in extra_input:senses.insert(extra_input[uid],"input")
    if len(ARGUMENT_PATTERN.findall(analysis))!=len(senses):raise ValueError((uid,senses,analysis))
    decisions=iter(senses)
    return ARGUMENT_PATTERN.sub(lambda _:ARGUMENT_KEYS[next(decisions)],analysis)


ZERO_KEYS = {"root": "math_zero_of_function", "value": "unta_cardinal_a_over_b",
             "ring divisor": "math_zero_divisor_in_a_ring", "vanishing divisor": "math_zero_divisor_of_a_section"}
ZERO_PATTERN = re.compile(r"\b(?:" + "|".join(ZERO_KEYS.values()) + r")\b")

OFFSET_PATTERN = re.compile(
    r"\b(unta_cardinal_[bc]_over_b)(?::[a-z]+)* "
    r"(?:math_(?:less_than|greater_than|steps_above|steps_below)|(?:more|less)(?::[a-z]+)* than)\b"
)


def apply_integer_offsets(uid, source, analysis):
    rows = sense_witnesses("integer-offset-readings.tsv").get(uid, ())
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    assert all(h == checksum for _, _, _, h in rows), uid
    if uid == "rh.0566.06" and "math_integer math_minus unta_cardinal_b_over_b" in analysis:
        return analysis
    matches = list(OFFSET_PATTERN.finditer(analysis))
    if len(matches) != len(rows):
        raise ValueError((uid, rows, analysis))
    reads = iter(rows)
    def replace(match):
        a, b, choice, _ = next(reads)
        cardinal = source[a:b].lower().split()[0]
        assert match[1] == ("unta_cardinal_b_over_b" if cardinal == "one" else "unta_cardinal_c_over_b"), uid
        if choice == "comparison":
            return match[0]
        op = "math_steps_above" if choice == "increment" else "math_steps_below"
        return match[1] + " " + op
    return OFFSET_PATTERN.sub(replace, analysis)


def apply_subtraction_readings(uid, source, analysis):
    rows = sense_witnesses("subtraction-readings.tsv").get(uid)
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    assert all(source[a:b].lower() == "less" and h == checksum for a,b,_,h in rows), uid
    marker = r"\bless(?::[a-z]+)*\b(?! than\b)"
    if rows[0][2] == "binary":
        return re.sub(marker, "math_minus", analysis)
    assert len(rows) == 1
    if not re.search(marker, analysis):
        return analysis
    one = "unta_cardinal_b_over_b"
    if uid == "rh.2835.07":
        return re.sub(one+r" math_degree "+marker, "math_degree math_minus "+one, analysis)
    if uid == "rh.3520.06":
        return re.sub(one+" "+marker+" math_dimension",
                      "math_dimension math_minus "+one, analysis)
    basis = {"rh.2577.10":"math_that_object math_degree ", "rh.5572.04":"math_that_object math_dimension "}.get(uid, "")
    return re.sub(r"\b(unta_cardinal_[bc]_over_b) "+marker, basis+r"math_minus \1", analysis)


UP_TO = {
    "range":"math_within_a_specified_range", "ambiguity":"math_modulo_a_stated_ambiguity",
    "factor":"math_with_a_stated_factor", "error":"math_with_a_stated_error",
    "exception":"math_apart_from_a_stated_subset",
    "annihilation":"math_up_to_annihilation_by",
}


POWER_BASES = {"one":r"(?:(?:math_)?negative(?::m)?|math_minus) unta_cardinal_b_over_b",
               "two":"unta_cardinal_c_over_b","size":"size","constant":"math_constant"}

# The earlier analysis lost the preposition, misplaced its complement, or
# mistook the exponent for an infinitive. Reconstruct these source witnesses.
POWER_ATTACHMENTS = {
    "0850.05":("size milton_successive:inf","size math_raised_to milton_successive:m"),
    "0989.06":("math_height:a math_minus","math_height:a math_raised_to math_minus"),
    "1248.09":("size math_square:psv:m many:m math_lift:pl math_per math_precision math_rank:inf",
               "size math_raised_to math_square of math_rank many:m math_lift:pl math_per math_precision"),
    "1303.04":("math_scale:a math_minus","math_scale:a math_raised_to math_minus"),
    "1320.12":("size:a math_minus","size:a math_raised_to math_minus"),
    "1394.05":("size math_minus","size math_raised_to math_minus"),
    "1394.10":("size math_minus","size math_raised_to math_minus"),
    "1399.05":("size:a math_minus","size:a math_raised_to math_minus"),
    "1403.03":("size math_minus","size math_raised_to math_minus"),
    "1405.06":("size math_minus","size math_raised_to math_minus"),
    "1427.01":("size math_minus","size math_raised_to math_minus"),
    "2964.08":("math_period unta_times_c_over_b","math_period math_raised_to unta_times_c_over_b"),
    "2983.02":("math_parameter:a math_prime math_power:inf","math_parameter:a math_raised_to math_prime"),
    "2985.07":("math_parameter:a math_prime math_power:inf","math_parameter:a math_raised_to math_prime"),
    "3755.01":("math_uniformizer unta_times_c_over_b","math_uniformizer math_raised_to unta_times_c_over_b"),
    "3830.10":("size math_minus","size math_raised_to math_minus"),
    "4032.06":("math_parameter unta_times_c_over_b","math_parameter math_raised_to unta_times_c_over_b"),
    "4035.02":("math_parameter unta_cardinal_haa_over_b","math_parameter math_raised_to unta_cardinal_haa_over_b"),
    "4338.06":("math_radius math_minus","math_radius math_raised_to math_minus"),
    "4361.05":("math_parameter:a math_minus","math_parameter:a math_raised_to math_minus"),
    "4489.02":("math_parameter unta_cardinal_jg_over_b","math_parameter math_raised_to unta_cardinal_jg_over_b"),
    "5430.02":("math_determinant unta_fraction_b_over_e math_power:inf","math_determinant math_raised_to unta_fraction_b_over_e"),
}


def apply_power_complements(uid, source, analysis):
    rows = sense_witnesses("power-complements.tsv").get(uid)
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    groups = {}
    for a,b,sense,h in rows:
        assert source[a:b].lower()=="to" and h==checksum, uid
        groups.setdefault(source[:a].lower().split()[-1],[]).append(sense)
    if uid[3:] in POWER_ATTACHMENTS:
        old, new = POWER_ATTACHMENTS[uid[3:]]
        analysis=analysis.replace(old,new)
    for base, senses in groups.items():
        if "exponent" not in senses:
            continue
        prefix=r"\b("+POWER_BASES.get(base,"math_"+base)+r"(?::[a-z]+)*) "
        if all(s=="exponent" for s in senses):
            analysis=re.sub(prefix+r"to\b",r"\1 math_raised_to",analysis)
        else:
            pattern=prefix+r"(to|math_raised_to)\b"
            matches=list(re.finditer(pattern,analysis))
            assert len(matches)==len(senses),(uid,senses,analysis)
            choices=iter(senses)
            analysis=re.sub(pattern,lambda m:m[1]+" math_raised_to" if next(choices)=="exponent" else m[0],analysis)
    return analysis


@lru_cache(None)
def power_expression_readings():
    result={}
    for line in (PACKAGE/"power-expression-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,a,b,sense,h,old,new=line.split("|")
            result.setdefault(uid,[]).append((int(a),int(b),sense,h,old,new))
    return result


def apply_power_expressions(uid, source, analysis):
    for a,b,sense,h,old,new in power_expression_readings().get(uid,()):
        assert source[a:b].lower()=="to" and h==sha256(source.encode()).hexdigest(),uid
        if sense=="exponent" and old!=new:
            analysis=re.sub(r"(?<!\S)"+re.escape(old)+r"(?!\S)",new,analysis,count=1)
    return analysis


@lru_cache(None)
def predicate_role_readings():
    result={}
    for line in (PACKAGE/"predicate-role-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,offset,word,old,new,reason,checksum=line.split("|")
            result.setdefault(uid,[]).append((int(offset),word,old,new,reason,checksum))
    return result


def apply_predicate_roles(uid, source, analysis):
    rows=predicate_role_readings().get(uid)
    if rows:
        checksum=sha256(source.encode()).hexdigest()
        for a,w,old,new,_,h in rows:
            assert source[a:a+len(w)]==w and checksum==h, (uid,a,w)
            if old!=new:
                analysis=re.sub(r"(?<!\S)"+re.escape(old)+r"(?!\S)",new,analysis,count=1)
    return analysis


@lru_cache(None)
def finite_predicates(filename="finite-predicate-readings.tsv"):
    result={}
    for line in (PACKAGE/filename).read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid,a,w,mode,old,new,h=line.split("|")
            result.setdefault(uid,[]).append((int(a),w,mode,old,new,h))
    return result


def restore_finite_predicates(uid, source, analysis, filename="finite-predicate-readings.tsv"):
    for a,w,mode,old,new,h in finite_predicates(filename).get(uid,()):
        assert source[a:a+len(w)].casefold()==w.casefold() and h==sha256(source.encode()).hexdigest(),uid
        if not old or old==new:
            continue
        if filename=="naming-corrections.tsv" and " " not in old and new==old+":a":
            first=re.search(r"(?<!\S)(?:"+re.escape(new)+"|"+re.escape(old)+r")(?!\S)",analysis)
            if first and first.group()==new:
                continue
        def contains(full,part):
            return re.search(r"(?<!\S)"+re.escape(part)+r"(?!\S)",full) is not None
        if contains(new,old) and contains(analysis,new):
            continue
        analysis=re.sub(r"(?<!\S)"+re.escape(old)+r"(?!\S)",lambda _:new,analysis,count=1)
    return analysis


INTEGRAL_TERM = re.compile(r"(?<!\S)math_integral(?:_(?:number|element|scheme|extension|domain|closure|morphism))?(?::[a-z]+)*(?!\S)")


@lru_cache(None)
def integral_readings():
    records = {}
    for line in (PACKAGE / "integral-readings.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            uid, offset, word, position, old, new, checksum = line.split("|")
            records.setdefault(uid, []).append((int(offset), word, int(position), old, new, checksum))
    return records


def apply_integral_readings(uid, source, analysis):
    rows = integral_readings().get(uid, ())
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    targets = list(INTEGRAL_TERM.finditer(analysis))
    # Replacing from the right keeps the offsets of earlier witnesses fixed.
    for offset, word, position, old, new, expected in reversed(rows):
        assert expected == checksum and source[offset:offset + len(word)] == word, uid
        if old == new or position >= len(targets):
            continue
        match = targets[position]
        if match.group() == old:
            analysis = analysis[:match.start()] + new + analysis[match.end():]
    analysis = re.sub(r"\bmath_integral_element:m math_element\b", "math_integral_element", analysis)
    return analysis


def apply_up_to_readings(uid, source, analysis):
    rows = sense_witnesses("up-to-readings.tsv").get(uid)
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    assert all(source[a:b].lower()=="up to" and h==checksum for a,b,_,h in rows), uid
    if uid == "rh.3041.05":
        return "math_sum of math_pad:m math_contribution:pl size of select:psv:m math_rectangle equal:gn ."
    if uid == "rh.5371.12":
        return "math_sum of it:pl:g math_degree:pl over all math_label:pl math_at_most math_flag math_dimension be:gn ."
    if uid == "rh.5077.04":
        return ("unta_ordinal_b_over_b math_ceiling_integer of math_exponent math_times each math_finite:m math_estimate_allowance take:imp "
                "and math_fractional_ideal with those math_order:pl math_form:imp .")
    if uid in {"rh.3409.02","rh.1980.11"}:
        return analysis.replace("up to ", "to ")
    if uid == "rh.2649.11":
        analysis=analysis.replace("up on math_display:psv:m math_power sign:inf", "up to sign on math_display:psv:m math_power")
    if uid == "rh.3440.13":
        analysis=analysis.replace("up into math_quotient by math_lattice math_boundary:inf",
                                  "up to math_boundary into math_quotient by math_lattice")
    pattern=r"\b(?:up(?: to)?|"+"|".join(UP_TO.values())+r")\b"
    matches=list(re.finditer(pattern, analysis))
    assert len(matches)==len(rows), (uid,analysis)
    choices=iter(rows)
    analysis=re.sub(pattern, lambda m: UP_TO[next(choices)[2]], analysis)
    analysis=analysis.replace("math_modulo_a_stated_ambiguity sign:inf", "math_modulo_a_stated_ambiguity sign")
    analysis=analysis.replace("math_modulo_a_stated_ambiguity change:inf", "math_modulo_a_stated_ambiguity change:ev")
    return analysis.replace("math_modulo_a_stated_ambiguity math_multiply:inf", "math_modulo_a_stated_ambiguity math_multiply:ev")


def apply_zero_readings(uid, source, analysis):
    rows = sense_witnesses("zero-readings.tsv").get(uid, ())
    if not rows:
        return analysis
    checksum = sha256(source.encode()).hexdigest()
    readings = []
    for start, end, sense, witness in rows:
        if checksum != witness or source[start:end].lower() not in ("zero", "zeros"):
            raise ValueError((uid, start, end))
        readings.append(ZERO_KEYS[sense])
    # The edited conditional makes the referent of "if one exists" explicit.
    if uid == "rh.0580.01" and "if such math_zero_of_function" in analysis:
        readings.append(ZERO_KEYS["root"])
    if len(ZERO_PATTERN.findall(analysis)) != len(readings):
        raise ValueError((uid, readings, analysis))
    ordered = iter(readings)
    analysis = ZERO_PATTERN.sub(lambda _: next(ordered), analysis)
    # The two compound readings supply their own noun head. Carry the case
    # and number previously assigned to the separate divisor onto that head.
    return re.sub(r"(math_zero_divisor_(?:in_a_ring|of_a_section)) math_divisor((?::[a-z]+)*)\b",
                  r"\1\2", analysis)


def normalize_analysis(uid, analysis, source, chapter):
    if uid in _CONDITIONAL and "math_could" in analysis:
        return _CONDITIONAL[uid]
    def replace(match):
        key,features = match.groups()
        stem = redirects()[key][0]
        if key=="math_us":
            return "use:gn" if uid in ("rh.4871.09","rh.5075.02") else "wepl:a"
        if key=="math_sett" and uid=="rh.2614.12":
            return "math_assign:cv"
        if key=="math_taxis":
            return "math_axis"
        if key=="math_did":
            return "do:pa"
        if key in ("math_crosse","math_passe","math_cub") and not features:
            features=":ev"
        if key=="math_undue" and not features:
            features=":gn" if uid=="rh.1447.09" else ":imp"
        return stem+features
    analysis = redirect_pattern().sub(replace,analysis)
    analysis = inherited_pattern().sub(lambda m: mathematical_readings()[m[0]],analysis)
    if "at once" in source.lower():
        immediate = uid[3:] in {"0662.05","1897.03","3725.10","4896.07"}
        analysis = analysis.replace("at unta_times_b_over_b", "immediately:adv" if immediate else "math_simultaneously")
    if "once more" in source.lower():
        analysis = re.sub(r"\bunta_times_b_over_b more(?::[a-z]+)*\b", "again", analysis)
    if "in addition to" in source.lower():
        analysis = analysis.replace("in math_sum_operation to", "together with")
    if re.search(r"\binfinite places?\b", source, re.I):
        analysis = re.sub(r"\bmath_infinite(?::m)? math_place\b",
                          "math_archimedean:m math_place", analysis)
    if re.search(r"\bprovided\b", source, re.I) and uid not in {"rh.2371.04", "rh.2692.01"}:
        if uid == "rh.5674.06":
            analysis = analysis.replace("math_column math_index:pl match provide:pa", "if math_column math_index:pl match:gn")
        analysis = re.sub(r"\bprovide:(?:pa|psv:cv|gn)\b(?: that\b)?", "if", analysis)
        for before, after in (("if math_map:pl:a", "if math_map:pl"), ("if this math_prime:a", "if this math_prime"),
                              ("if keep:psv:m math_exponent:a", "if keep:psv:m math_exponent"),
                              ("if math_kernel math_transformation:pl:a","if math_kernel math_transformation:pl")):
            analysis = analysis.replace(before, after)
    reductions = sense_witnesses("reduction-readings.tsv").get(uid, ())
    if reductions:
        choices = {sense for _, _, sense, _ in reductions}
        checksum = sha256(source.encode()).hexdigest()
        assert len(choices) == 1 and all(h == checksum for _, _, _, h in reductions), uid
        choice = choices.pop()
        if choice == "modulus":
            analysis = re.sub(r"\bdamei_lessen(?::[a-z]+)* math_power\b", "math_reduction_modulus", analysis)
        elif choice != "diminish":
            stem = "math_equivalent_reduction" if choice == "rewrite" else "math_pass_to_the_quotient"
            analysis = re.sub(r"\b(?:damei_lessen|math_equivalent_reduction)\b",stem,analysis)
    if uid in multiplication_readings():
        checksum, mood = multiplication_readings()[uid]
        assert checksum == sha256(source.encode()).hexdigest(), uid
        if uid == "rh.2667.03":
            analysis = analysis.replace("one may instead", "one instead")
        if uid == "rh.3967.06":
            analysis = analysis.replace("must math_multiply", "math_multiply")
        if uid == "rh.3196.05":
            analysis = analysis.replace("to math_multiply:adv", "math_multiply:inf")
        if uid == "rh.4227.07":
            analysis = analysis.replace("do not", "not")
        analysis = re.sub(r"\bmath_multiply:(?:adv|pl)(?::a)?\b", "math_multiply:"+mood, analysis)
    if re.search(r"\bkill(?:ed|ing|s)?\b",source,re.I):
        analysis=re.sub(r"\bkill\b","math_annihilate_algebraically",analysis)
    if re.search(r"\bsigned\b",source,re.I):
        analysis=re.sub(r"\bsign:(?:gn|pa|psv:m|psv:cv)\b","math_signed:m",analysis)
    if "squared" in source.lower() and uid[3:] not in {"3695.01","3695.07","3757.06"}:
        if not re.search(r"\bsquare (?!of |root\b|norm\b)",source,re.I):
            analysis=re.sub(r"\bmath_square:(?:m|pa|psv:cv)\b", "math_square:psv:m", analysis)
    analysis = analysis.replace("hobbes_exception", "math_exceptional_case")
    analysis = analysis.replace("dam_agreement","math_agreement_of_mathematical_data")
    analysis = HOMONYM_PATTERN.sub(lambda m:"math_"+MATHEMATICAL_HOMONYMS[m[0]],analysis)
    analysis = re.sub(r"\bdam_dot(?::m)? math_product\b","math_coordinate_dot_product",analysis)
    analysis = re.sub(r"\bdeck_surface(?::m)? math_transformation\b","math_deck_transformation",analysis)
    analysis = analysis.replace("deck_surface","math_deck_transformation:m")
    analysis = re.sub(r"\bof interest_charge\b","math_under_consideration:m",analysis)
    analysis = re.sub(r"\bouter_surface(?::m)? math_product\b","math_outer_product_of_vectors",analysis)
    analysis = analysis.replace("outer_surface","math_enclosing_or_outside")
    analysis = analysis.replace("princely_territory",
        "math_principal_polarization_property" if uid=="rh.5237.05" else "math_single_generator_property")
    analysis = re.sub(r"\bbowls_turning_bias(?::m)? choice\b","math_weighted_choice",analysis)
    analysis = re.sub(r"\bkjv_consumption cost\b","math_flow_capacity_cost",analysis)
    if uid[3:] in {"1499.01","3498.06","3507.05","3580.06","3783.10"}:
        analysis = analysis.replace("milton_alternate",
            "math_change_by_a_sign_under_permutations" if uid=="rh.1499.01" else "math_antisymmetrize")
    if chapter == 56 and "depth of a cusp" in source.lower():
        analysis = analysis.replace("math_depth_of_filtration of math_cusp","math_depth_in_a_cusp")
    if re.search(r"\bgood (abelian )?quotient(s)?\b",source,re.I):
        analysis=re.sub(r"\bgood(?::m)? (?:math_abelian(?::m)? )?math_quotient\b",
                        "math_abelian_quotient_with_good_reduction",analysis)
    if re.search(r"\bgood reduction\b",source,re.I):
        analysis=re.sub(r"\bgood(?::m)? math_reduction\b","math_good_reduction",analysis)
    analysis = re.sub(r"\bmath_group(?::m)? law\b","math_group_multiplication_law",analysis)
    if uid[3:] in {"1061.11","3520.06","5668.02","5668.03"}:
        analysis=re.sub(r"\b(?:math_probability )?law\b","math_probability_law",analysis)
    else:
        analysis=re.sub(r"\blaw\b","math_mathematical_law",analysis)
    if "gathering_signature" in analysis:
        analysis = re.sub(r"\bgathering_signature(?::m)? math_coefficient\b",
                          "math_prescribed_signature_coefficient",analysis)
        if chapter in (147,148) or uid == "rh.1441.03":
            signature = "signature_at_the_real_places"
        elif chapter in (80,81,84,87) or uid == "rh.3112.02":
            signature = "signature_of_a_tangent_action"
        else:
            signature = "signature_of_a_hermitian_form"
        analysis = analysis.replace("gathering_signature","math_"+signature)
    # Here "different" names the ramification ideal. Its inverse already
    # has the registered name "codifferent". Elsewhere it is an adjective.
    if uid[3:] in set("""
        1036.02 1036.03 1036.06 1292.04 1295.01 1295.02 1295.06 1296.01
        1296.02 1296.06 1299.07 2755.01 2757.01 2757.08 2757.13 2758.01
        2759.03 2759.05 2760.01 2760.02 2760.03 2760.04 2760.06 2761.01
        2761.03 2761.07 3612.01 3612.04 3612.10 3612.13 3661.05 4048.01
        4048.06 4048.10 4084.04 4919.02 4919.05 4919.06 5165.02 5320.02
        5403.03 5403.05 5404.01 5404.02 5404.06 5404.07 5405.03 5405.06
        5507.03 5507.04 5507.06
    """.split()):
        analysis = re.sub(r"\bmath_inverse(?::m)? math_absolute:m different(?::m)?\b",
                          "math_absolute:m math_codifferent", analysis)
        analysis = re.sub(r"\bmath_inverse(?::m)? different(?::m)?\b", "math_codifferent", analysis)
        analysis = re.sub(r"\bdifferent(?::m)?(?: math_ideal)?\b", "math_different_ideal", analysis)
    analysis = re.sub(r"\bfloor\b", "math_integer_floor", analysis)
    if uid[3:] in {"5480.01","5482.04","5485.01","5485.07","5487.01","5487.03","5489.06","5489.07"}:
        analysis = analysis.replace("math_sequence_tail", "math_superlevel_tail")
    analysis = analysis.replace("joust_tilt", "math_perfectoid_tilt")
    analysis = analysis.replace("resolution_resolve", "math_resolution_of_singularities" if uid=="rh.5491.09" else "math_homological_resolution")
    analysis = analysis.replace("crown_arrange", "math_adjust_a_parameter")
    if chapter == 151:
        analysis = analysis.replace("chain_link", "math_simplicial_link")
    elif uid[3:] in {"1611.01","1663.07","1670.04"}:
        analysis = analysis.replace("chain_link","math_linked_segments")
    elif 4196 <= int(uid.split(".")[1]) <= 4230:
        analysis = analysis.replace("chain_link","math_link_of_two_isotropic_spaces")
    if "variety_forms" in analysis:
        analysis = re.sub(r"\bmath_abelian(?::m)? variety_forms\b", "math_abelian_variety", analysis)
        analysis = analysis.replace("variety_forms", "math_algebraic_variety")
    if re.search(r"\bformal degrees?\b", source, re.I):
        analysis = re.sub(r"\bformal_orderly(?::m)? math_degree\b", "math_formal_degree_of_a_representation", analysis)
    analysis = re.sub(r"\bformal_orderly(?::m)? math_group\b","math_formal_group",analysis)
    analysis = re.sub(r"\bformal_orderly(?::m)? math_adjoint\b","math_formal_adjoint",analysis)
    geometric_formal = r"\bformal (?:arc|chart|completion|coordinate|endomorphism|existence|family|geometry|germ|neighbou?rhood|projective|smoothness|system|torus|uniformization|unramifiedness|étaleness)\b"
    if re.search(geometric_formal,source,re.I):
        analysis=analysis.replace("formal_orderly","math_formal_on_thickenings")
    analysis = analysis.replace("formal_orderly","math_formal_in_algebra")
    if uid == "rh.0862.05":
        analysis = re.sub(r"\bmath_(?:module|absolute_value) of math_idele\b", "math_idele_norm of math_idele", analysis)
    analysis = analysis.replace("recall_from_exile", "math_recall_a_result")
    analysis = analysis.replace("version_text", "math_variant_of_a_construction")
    if "milton_dilate" in analysis:
        nominal = uid[3:] in {"0682.10", "0743.07","1000.06","1251.06","1251.07"}
        analysis = analysis.replace("milton_dilate", "math_dilation" if nominal else "math_rescale")
    if uid[3:] in {"0717.11","1639.01"}:
        analysis = analysis.replace("math_homogeneous_of_degree", "math_homogeneous_under_a_group")
    if "cell_prospero_dwelling" in analysis:
        if chapter == 23:
            sense = "occupancy_cell"
        elif uid[3:] in {"1610.16", "1669.05"}:
            sense = "matrix_array_cell"
        elif chapter in {153,168}:
            sense = "topological_cell"
        elif chapter in {49,282}:
            sense = "partition_cell"
        else:
            sense = "pivot_stratum"
        analysis = analysis.replace("cell_prospero_dwelling", "math_" + sense)
    if "predecessor_office" in analysis:
        earlier = {"1431.01","1497.05","2202.14","2520.04","2759.02","2767.01",
                   "3517.07","3527.07","4456.04","5029.06"}
        inverse = {"3250.03","3250.04","3250.05","3250.07","3317.02","3317.03","3317.05","3317.09"}
        predecessor = "preceding_term" if uid[3:] in earlier else (
            "inverse_orbit_step" if uid[3:] in inverse else "integer_predecessor")
        analysis = analysis.replace("predecessor_office", "math_" + predecessor)
    if "extract_ingredient" in analysis:
        roots = {"0621.06","1941.02","3229.13","5246.04","5254.14"}
        factors = {"0974.04","0975.15","1044.06","1267.11","3756.01","3756.08","3757.05",
                   "4247.02","4527.13","4585.01","4588.05","4588.18"}
        sense = "take_a_root" if uid[3:] in roots else (
            "extract_a_factor" if uid[3:] in factors else "isolate")
        analysis = analysis.replace("extract_ingredient", "math_" + sense)
    if "math_name_jacobian" in analysis and re.search(r"\bJacobians?\b", source):
        matrix = {"1841.07","1915.11","2021.06","2095.07","2108.04","2108.05","2108.07",
                  "2181.04","2213.05","2220.06","2220.07","2246.04","2333.05","2414.02",
                  "2414.03","2414.05","2415.05","2555.03","2616.05"}
        sense = "jacobian_of_a_curve" if uid == "rh.2288.09" else (
            "jacobian_matrix" if uid[3:] in matrix else "jacobian_determinant")
        analysis = analysis.replace("math_name_jacobian", "math_" + sense)
    if "singularity_manner" in analysis:
        sense = "math_singularity_of_a_matrix" if uid in {"rh.4269.03","rh.4276.07"} else "math_analytic_singularity"
        analysis = analysis.replace("singularity_manner", sense)
    analysis = re.sub(r"\bmath_name_chinese remain\b", "math_name_chinese math_euclidean_remainder", analysis)
    if "fundamental theorem of calculus" in source.lower():
        analysis = analysis.replace("math_theorem of math_derivative", "math_theorem of math_differential_and_integral_calculus")
    analysis = re.sub(r"\bmath_exact(?::m)? (math_sequence|math_complex|math_functor)\b",
                      r"math_algebraic_exactness:m \1", analysis)
    analysis = re.sub(r"\botherwise:(?:imp|gn|pa)\b", "otherwise", analysis)
    if re.search(r"\bround\b",analysis):
        reading = "around" if uid in {"rh.1785.02", "rh.3254.12", "rh.5272.04"} else "math_round_numerically"
        analysis = re.sub(r"\bround\b", reading, analysis)
    if chapter == 9 or uid in {"rh.5667.07", "rh.5669.04", "rh.5671.04"}:
        analysis = re.sub(r"\bshape\b", "math_gamma_shape", analysis)
    if uid[3:] in INTEGRAL_OVER:
        sense="math_integral_morphism" if uid[3:] in INTEGRAL_MORPHISMS else "math_integral_element"
        analysis=re.sub(r"\bmath_integral(?:_number)?(?::m)? over\b",sense+":m over",analysis)
    analysis=re.sub(r"\bkjv_sole\b","only",analysis)
    if chapter!=48:
        analysis=analysis.replace("kjv_thickness","math_infinitesimal_thickness")
    if "milton_descent" in analysis:
        if chapter==34:reading="descent_in_permutation"
        elif chapter in (44,141,144,145,151):reading="decreasing_induction"
        else:reading="descent_of_data"
        analysis=analysis.replace("milton_descent","math_"+reading)
    if "milton_contraction" in analysis:
        if chapter in (33,90,161,162,247,248) or uid in ("rh.1899.01","rh.2215.02","rh.2215.03","rh.2255.12"):
            reading="ideal_contraction"
        elif chapter in (73,110,111,204) or uid in ("rh.3527.12","rh.3543.01","rh.3544.01"):
            reading="norm_contraction"
        elif uid=="rh.3539.15":reading="homotopy_contraction"
        elif chapter in (30,32,118,125,126,152,168,202,221,240,244) or uid in ("rh.1935.02","rh.1935.06"):
            reading="tensor_contraction"
        else:reading="chain_contraction"
        analysis=analysis.replace("milton_contraction","math_"+reading)
    analysis=analysis.replace("math_partition of math_multiplicative_identity","math_partition_of_unity")
    analysis=re.sub(r"math_harmonic_in_analysis(?::m)? math_(sum|series|oscillator)\b",r"math_harmonic_\1",analysis)
    analysis = re.sub(r"\b(math_therefore|math_in_particular|math_conversely|thus|hence|indeed|finally|math_uniformly):(?:imp|pa|gn)\b",r"\1",analysis)
    if source.lower().startswith("indeed "):
        tokens=analysis.split()
        index=next((i for i,s in enumerate(tokens) if s.split(":")[0]=="indeed"),None)
        if index is not None:
            tokens.pop(index)
            analysis=" ".join(["indeed",*tokens])
    analysis=re.sub(r"\b(math_times|math_plus|math_minus|math_divided_by|math_multiplied_by):a\b",r"\1",analysis)
    if re.search(r"\bwould (?:(?:also|itself|then|therefore) )*be\b",source,re.I):
        # In the English copular conditional the complements may be long.
        # Keep intervening material intact, and stop at another clause or finite verb.
        analysis=re.sub(r"\bwould ((?:(?!(?:be:|if |because |would ))[\w:/+]+ )*?)be:gn\b",
                        r"\1be:cond:gn",analysis)
    if chapter in (3, 17):
        analysis=re.sub(r"\bmath_modulus\b","math_absolute_value",analysis)
    if chapter in (17,20):
        analysis = analysis.replace("math_transition_of_data", "math_cutoff_transition")
    if chapter==3:
        analysis=re.sub(r"\bkjv_circuit\b","math_oriented_circuit",analysis)
    if chapter in (1,2,3):
        analysis=re.sub(r"\blaw\b","math_mathematical_law",analysis)
    if "milton_cone" in analysis:
        complexes = {82,88,89,90,103,104,105,107,109,125,126,158,163}
        cone = "mapping_cone" if chapter in complexes else "cone_a_chain" if chapter==151 else "scaling_cone"
        analysis = analysis.replace("milton_cone","math_"+cone)
    if "milton_polar" in analysis:
        if chapter in (42,65,173,174,175): pole="polar_factorization"
        elif chapter in (121,186): pole="polar_bilinear"
        elif chapter in (53,179,217) or "polar term" in source.lower():pole="pole_part"
        else:pole="polar_coordinates"
        analysis = analysis.replace("milton_polar","math_"+pole)
    analysis = apply_primitive_readings(uid, source, analysis)
    analysis = apply_argument_readings(uid,source,analysis)
    analysis = apply_integer_offsets(uid, source, analysis)
    analysis = apply_subtraction_readings(uid, source, analysis)
    analysis = apply_up_to_readings(uid, source, analysis)
    analysis = apply_power_complements(uid, source, analysis)
    analysis = apply_power_expressions(uid, source, analysis)
    analysis = apply_predicate_roles(uid, source, analysis)
    analysis = restore_finite_predicates(uid, source, analysis)
    analysis = restore_finite_predicates(uid, source, analysis, "clause-force-readings.tsv")
    analysis = apply_integral_readings(uid, source, analysis)
    analysis = re.sub(r"\bmath_partial_operation:m math_(summation|derivative|fraction|trace)\b",
                      lambda m: {"summation":"math_summation_by_parts","derivative":"math_partial_derivative",
                                 "fraction":"math_partial_fraction_term","trace":"math_partial_trace"}[m[1]],analysis)
    analysis = re.sub(r"\bmath_summation by part:pl\b","math_summation_by_parts",analysis)
    if uid in {"rh.1164.07","rh.1164.09","rh.1405.13"}:
        analysis=analysis.replace("math_partial_operation:m","math_with_specified_euler_factors_omitted:m")
    if uid in {"rh.3240.05","rh.3241.01","rh.3265.09","rh.3273.05","rh.5816.01","rh.5816.04"}:
        analysis=re.sub(r"math_partial_operation:m (?:math_ideal(?::[a-z]+)? )?math_zeta\b","math_ideal_class_zeta",analysis)
    if uid=="rh.5817.01":
        analysis=analysis.replace("math_partial_operation:m math_function","math_ideal_class_zeta math_function")
    analysis = apply_zero_readings(uid, source, analysis)
    analysis = restore_finite_predicates(uid, source, analysis, "predicate-and-attachment.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "calculation-and-remainder-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "naming-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "gerund-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "order-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "introductory-predicate-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "translate-form-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "parity-and-disjointness-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "entire-proper-strip-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "point-and-pullback-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "necessity-and-subobject-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "anaphora-and-precedence-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "moduli-and-geometric-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "divisors-and-chain-conditions-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "averages-and-integration-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "exponents-and-measure-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "stipulated-predicates-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "complexes-and-supplementary-conditions-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "modulus-and-clause-heads-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "clause-complements-and-precedence-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "prior-selection-and-integer-offsets-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "commands-after-an-introduction-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "centers-and-trace-duals-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "contraction-in-context-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "spacing-and-cycle-boundaries-corrections.tsv")
    analysis = restore_finite_predicates(uid, source, analysis, "torsion-levels-and-idelic-moduli-corrections.tsv")
    analysis=restore_finite_predicates(uid, source, analysis, "postnominal-modifier-corrections.tsv")
    analysis=restore_finite_predicates(uid, source, analysis, "ordered-word-corrections.tsv")
    analysis=restore_finite_predicates(uid, source, analysis, "temporal-and-half-integral-corrections.tsv")
    analysis=restore_finite_predicates(uid, source, analysis, "placing-and-number-field-places-corrections.tsv")
    return restore_finite_predicates(uid, source, analysis, "arithmetic-carry-corrections.tsv")

