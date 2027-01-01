"""Striders: huge walking war machines on two legs. Slow, heavy and deliberate, and drawn mid-stride so the Walk button works."""
import math

import munitions as ammo
import parts as kit
from aircraft import person, roundel
from ballistics import beaten, blast, punch, shot_range, speed
from nations import NATIONS, flag
from ship_draw import line, oval, poly, rect
from ship_model import mage_time

BODIES = ["Hunched (head low between the shoulders)", "Upright (like a knight)", "Gun house on legs"]
KNEES = ["Forward (like a person)", "Backward (like a bird)"]
HEADS = ["Helmet with eye slits", "Beast's head", "Glass cockpit", "Skull", "Small turret"]
GUN, HOW, RAPID, FLAME, FIST, BLADE, NOTHING = "Long heavy gun", "Short siege howitzer", "Rapid-fire guns (six barrels)", "Flame projector", "Giant fist", "Chain blade", "Nothing"
ARMS = [NOTHING, GUN, HOW, RAPID, FLAME, FIST, BLADE]
TURRET, ROCKETS, FLAK, LIGHT = "Gun turret", "Rocket rack", "Anti-aircraft guns", "Searchlight"
TOPS = [NOTHING, TURRET, ROCKETS, FLAK, LIGHT]
BEAM = "Spice beam"
CHESTS = [NOTHING, "Machine guns", FLAME, BEAM]
ENGINES = {  # tonnes per horsepower, share of the power that reaches the legs, kg of fuel per horsepower hour
    "Diesel and electric motors": (0.0110, 0.60, 0.19), "Steam turbines and hydraulics": (0.0085, 0.52, 0.40), "Petrol and hydraulics": (0.0060, 0.50, 0.30), "Uranium reactor": (0.0170, 0.55, 0.0)}
DEFAULT = dict(shell=ammo.STD_SHELL, shell2=ammo.NONE, bullets=ammo.BALL, kind="Strider", name="New strider", nation="Union",
    body=BODIES[0], head=HEADS[0], tall=42.0, bulk=112, crew=46, front=240, side=150, legarm=140,
    knees=KNEES[0], legs=46, thick=11.5, foot=29, step=36, pose=14,
    drive="Steam turbines and hydraulics", hp=92000, fuel=380, cool=420,
    right=GUN, left=GUN, gun=30.5, barrel=45, guns=2, rounds=60, top1=ROCKETS, top2=FLAK, topcal=13.0, tubes=16, chest=BEAM, flak=8, mgs=10,
    banner=True, spikes=False, chapel=False, alloy=False, stab=True, night=False, sealed=True, radio=True, smoke=False, sinkrods=True,
    m_engine=False, m_guns=False, m_armour=False, mages=60)
PRESETS = {
    "Detriment": dict(DEFAULT),
    "Battle strider": dict(DEFAULT, body=BODIES[1], head=HEADS[0], tall=28.0, bulk=104, crew=22, front=150, side=100, legarm=90, thick=10.0, foot=22, step=42, hp=24000, fuel=80, cool=130,
        right=GUN, left=FIST, gun=21.0, barrel=45, guns=1, top1=TURRET, top2=TURRET, topcal=10.5, tubes=8, chest="Machine guns", flak=4, mgs=6, chapel=True),
    "Hunter strider": dict(DEFAULT, body=BODIES[0], head=HEADS[1], tall=15.0, bulk=100, crew=7, front=70, side=45, legarm=40, knees=KNEES[1], thick=8.0, foot=19, step=64, hp=4300, fuel=8, cool=48, drive="Diesel and electric motors",
        right=RAPID, left=FLAME, gun=5.7, barrel=50, guns=1, rounds=100, top1=NOTHING, top2=NOTHING, chest=NOTHING, flak=0, mgs=4, banner=False, sinkrods=False),
    "Siege strider": dict(DEFAULT, body=BODIES[2], head=HEADS[4], tall=16.0, bulk=112, crew=12, front=80, side=50, legarm=50, knees=KNEES[1], thick=10.0, foot=23, step=46, hp=4200, fuel=14, cool=55,
        right=HOW, left=HOW, gun=21.0, barrel=16, guns=1, rounds=40, top1=FLAK, top2=ROCKETS, topcal=11.0, tubes=12, chest="Machine guns", flak=2, mgs=4, banner=False, sinkrods=False),
    "Knight strider": dict(DEFAULT, body=BODIES[1], head=HEADS[0], tall=11.5, bulk=94, crew=3, front=50, side=32, legarm=28, thick=7.6, foot=17, step=70, hp=1350, fuel=1.8, cool=20, drive="Diesel and electric motors",
        right=GUN, left=BLADE, gun=7.5, barrel=40, guns=1, rounds=60, top1=NOTHING, top2=ROCKETS, topcal=8.0, tubes=6, chest=NOTHING, flak=0, mgs=2, sinkrods=False),
    "Line strider": dict(DEFAULT, body=BODIES[0], head=HEADS[2], tall=12.5, bulk=108, crew=5, front=60, side=40, legarm=35, thick=8.4, foot=20, step=56, hp=1800, fuel=3.5, cool=50, drive="Diesel and electric motors",
        right=GUN, left=RAPID, gun=7.5, barrel=40, guns=1, rounds=80, top1=ROCKETS, top2=NOTHING, topcal=9.0, tubes=10, chest="Machine guns", flak=0, mgs=4, banner=False, sinkrods=False),
    "Scout strider": dict(DEFAULT, body=BODIES[2], head=HEADS[2], tall=8.0, bulk=92, crew=2, front=22, side=14, legarm=12, knees=KNEES[1], thick=6.6, foot=17, step=72, hp=430, fuel=0.6, cool=16, drive="Petrol and hydraulics",
        right=GUN, left=RAPID, gun=3.7, barrel=45, guns=1, rounds=100, top1=LIGHT, top2=NOTHING, chest=NOTHING, flak=0, mgs=1, banner=False, sinkrods=False, sealed=False),
}
TABS = {
    "Body": [("tall", "Height", 6, 60, 0.5, "m"), ("body", "Body", BODIES), ("bulk", "How bulky it is", 70, 150, 1, "%"), ("head", "Head", HEADS), ("crew", "Crew", 1, 120, 1, ""),
             ("front", "Front armour", 10, 500, 1, "mm"), ("side", "Side and back armour", 8, 350, 1, "mm")],
    "Legs": [("knees", "Knees", KNEES), ("legs", "Leg length, share of the height", 38, 58, 1, "%"), ("thick", "Leg thickness, share of the height", 4, 16, 0.1, "%"), ("foot", "Foot width, share of the height", 8, 30, 1, "%"),
             ("legarm", "Leg armour", 0, 350, 1, "mm"), ("step", "Length of a step, share of the leg", 15, 80, 1, "%"), ("pose", "Pose (drag to walk)", 0, 100, 1, "%")],
    "Engine": [("drive", "Engine", list(ENGINES)), ("hp", "Engine power", 100, 160000, 50, "hp"), ("fuel", "Fuel", 0, 1500, 0.1, "t"), ("cool", "Cooling (guns and engines make heat)", 2, 1200, 1, "")],
    "Arms": [("right", "Right arm", ARMS), ("left", "Left arm", ARMS), ("gun", "Arm gun calibre", 2, 46, 0.1, "cm"), ("barrel", "Barrel length, in calibres", 10, 65, 1, "cal"), ("guns", "Barrels side by side on each arm", 1, 3, 1, ""), ("rounds", "Shells for each barrel", 10, 200, 5, "")],
    "Body guns": [("top1", "Right shoulder", TOPS), ("top2", "Left shoulder", TOPS), ("topcal", "Shoulder gun or rocket calibre", 3, 24, 0.1, "cm"), ("tubes", "Rockets in each rack", 4, 40, 2, ""), ("chest", "In the chest", CHESTS),
                  ("flak", "Anti-aircraft guns on each shoulder that has them", 0, 16, 1, ""), ("mgs", "Machine guns against infantry", 0, 24, 1, "")],
    "Ammo": [*ammo.SHELL_ROWS, ammo.BULLET_ROW],
    "Tech": [("sealed", "Sealed against spice gas (for NOD)"), ("radio", "Radio set"), ("sinkrods", "Heat pipes down the legs"), ("smoke", "Smoke launchers"), ("alloy", "Welded alloy steel (tougher for its weight)"), ("stab", "Steadied guns (fire while walking)"), ("night", "Night vision"),
             ("banner", "Banners"), ("chapel", "Battlements on the shoulders"), ("spikes", "Spikes")],
}
D8 = 7.85 / 1000


def shape(d):
    """The main sizes in metres."""
    H, b = d["tall"], d["bulk"] / 100
    leg = H * d["legs"] / 100
    kind = BODIES.index(d["body"])
    trunk = (H - leg) * (0.84, 0.76, 0.86)[kind]  # hips to the top of the back
    wide = H * (0.30, 0.25, 0.31)[kind] * b
    deep = H * (0.25, 0.19, 0.30)[kind] * b
    return dict(H=H, leg=leg, kind=kind, trunk=trunk, wide=wide, deep=deep, thick=H * d["thick"] / 100, foot=H * d["foot"] / 100 * 0.62, length=H * d["foot"] / 100 * 0.95, hip=wide * 0.33)


def tidy(name):
    return name.split(" (")[0].lower()


@kit.install
def calc(d):
    fit = d["fit"]
    mill, tube = fit.mill, fit.gun
    s = shape(d)
    H, leg, trunk, W, D, t = s["H"], s["leg"], s["trunk"], s["wide"], s["deep"], s["thick"]
    vol = trunk * W * D * 0.78
    skin = lambda w, h, dp: (w * h, w * h + 2 * dp * h + 1.5 * w * dp)  # front, the rest
    f, rest = skin(W, trunk, D)
    pads = 2 * (0.17 * H * d["bulk"] / 100) ** 2 * 1.6
    head = (0.075 * H) ** 2 * 5
    armour = (f * d["front"] + (rest * 0.62 + pads) * d["side"] + head * d["front"]) * D8 * 0.86 * fit.plate.weight
    legplate = 2 * math.pi * t * leg * 0.72 * d["legarm"] * D8 * fit.plate.weight
    arms = [d["right"], d["left"]]
    tops = [d["top1"], d["top2"]]
    fx = ammo.shells(d)
    cal = d["gun"]
    v0 = {GUN: speed(d["barrel"], 1.05), HOW: speed(d["barrel"], 0.6)}
    count = lambda what, where: sum(1 for x in where if x == what)
    n_gun, n_how, n_rapid = count(GUN, arms) * d["guns"], count(HOW, arms) * d["guns"], count(RAPID, arms) * d["guns"]
    shell = 0.0159 * cal**3 * fx.weight / 1000
    rcal = min(cal, 8.0)  # the rapid guns stay small, however big the main guns are
    barrel_t = 0.0016 * cal**3 * d["barrel"] / 45 * 1.7 * tube.weight + 0.06
    load = (n_gun + n_how) * shell * 1.45 * d["rounds"] + n_rapid * 0.0159 * rcal**3 / 1000 * 1.45 * d["rounds"] * 8
    weapons = (n_gun + 0.75 * n_how) * barrel_t + n_rapid * (0.0016 * rcal**3 * 6 * 1.4 + 0.12) + load
    limb = 0.00042 * H**3 * d["bulk"] / 100  # one bare arm with its machinery
    weapons += limb * sum(x != NOTHING for x in arms) + limb * 0.9 * (count(FIST, arms) + count(BLADE, arms)) + 0.00022 * H**3 * count(FLAME, arms)
    tcal = d["topcal"]
    weapons += count(TURRET, tops) * (0.0016 * tcal**3 * 1.7 + 0.3 + 0.0159 * tcal**3 / 1000 * 1.45 * 80 + (0.1 * H) ** 2 * d["side"] * 0.6 * D8 * 3)
    rocket = 0.0125 * tcal**3 * 2.4 / 1000
    weapons += count(ROCKETS, tops) * (rocket * d["tubes"] * 4 * 1.4 + 0.2) + count(FLAK, tops) * d["flak"] * 0.9 + 0.15 * count(LIGHT, tops) + 0.12 * d["mgs"]
    weapons += {NOTHING: 0, "Machine guns": 0.3, FLAME: 0.00016 * H**3 + 0.2, BEAM: 0.0011 * H**3 + 2}[d["chest"]]
    frame = 0.105 * vol * (0.85 if d["alloy"] else 1) + 0.0010 * H**2.6
    legs = 2 * 7.85 * 0.16 * math.pi / 4 * t * t * leg + 2 * 0.30 * s["foot"] * s["length"] * max(0.4, 0.03 * H) + 0.0006 * H**3
    per_hp, eff, burn = ENGINES[d["drive"]]
    if mill:
        burn = mill.burn * 0.95
    engines = kit.engine(d, d["hp"] * per_hp + (40 if d["drive"] == "Uranium reactor" else 0.4), 0.0025, 0.62 if d["drive"][0] in "SU" else 1) + 0.05 * d["cool"]
    tech = 0.10 * d["crew"] + (0.4 + 0.004 * vol) * d["sealed"] + 0.15 * d["radio"] + 0.1 * d["smoke"] + 0.0002 * H**2.6 * d["sinkrods"] + (0.0004 * H**3) * d["chapel"] + 0.1 * d["spikes"]
    parts = {"Body": frame, "Legs": legs + legplate, "Engines": engines, "Fuel": d["fuel"], "Armour": armour, "Weapons": weapons, "Crew and tech": tech}
    total = sum(parts.values())
    # one leg holds it all up in the middle of a step
    by_leg = 150e6 * 0.07 * t**3 * (1.4 if d["m_armour"] else 1) * (1.15 if d["alloy"] else 1) / (0.052 * H * 9810 * 2.1)
    ground = s["foot"] * s["length"]
    by_mud = ground * 62
    capacity = min(by_leg, by_mud)
    pressure = total / ground / 10  # kg per square cm, on one foot
    # speed: a slow, planted walk. Each leg swings like a pendulum, held back so the weight never runs away
    stride = leg * d["step"] / 100 * 2  # one full cycle, two steps
    beat = 2 * (0.72 + 0.006 * H) * math.pi * math.sqrt(0.67 * leg / 9.81)
    v_swing = stride / beat
    v_power = d["hp"] * (2 if d["m_engine"] else 1) * 746 * eff / (total * 9810 * 0.30)
    v = min(v_swing, v_power)
    kmh = v * 3.6
    cycle = stride / max(0.05, v)
    used = min(1, v / max(0.01, v_power))
    reach = None if not burn else d["fuel"] * 1000 / (d["hp"] * burn * max(0.3, used)) * kmh * 0.85
    # heat, like a kettle: guns and engines fill it, cooling empties it
    rate = lambda c, how=False: 12 / (1 + 0.035 * c**1.5) * (0.8 if how else 1)
    hot = 0.0009 * d["hp"] * used * (0.2 if d["drive"] == "Uranium reactor" else 1) * 2.2 + (n_gun + 0.6 * n_how) * 0.055 * cal**2 * rate(cal) / 3 + n_rapid * 0.055 * rcal**2 * rate(rcal) * 1.4 + count(TURRET, tops) * 0.055 * tcal**2 * rate(tcal) / 3
    hot += count(ROCKETS, tops) * d["tubes"] * 0.25 + (count(FLAME, arms) + (d["chest"] == FLAME)) * 0.35 * H + (3.2 * H if d["chest"] == BEAM else 0)
    cold = d["cool"] * (1.2 if d["sinkrods"] else 1)
    steady = min(1, cold / max(0.1, hot))
    tough = fit.plate.strong * (1.4 if d["m_armour"] else 1) * (1.15 if d["alloy"] else 1)
    fr, sd = d["front"] * tough, d["side"] * tough
    proof = "Rifles" if sd < 13 else "Heavy MGs" if fr < 24 else "Light cannon" if fr < 40 else "Field guns" if fr < 75 else "Nearly anything" if fr < 170 else "Most big guns"
    angle = 25
    shots = {}  # what each kind of gun can do: reach in km, armour beaten in mm
    boost = 1.6 if d["m_guns"] else 1
    bore, throw = boost * tube.pen, tube.reach
    if n_gun:
        shots[GUN] = (shot_range(cal, v0[GUN], angle) * fx.reach * throw, beaten(punch(cal, v0[GUN]) * bore * fx.pen))
    if n_how:
        shots[HOW] = (shot_range(cal, v0[HOW], 45) * fx.reach * throw, beaten(punch(cal, v0[HOW]) * 0.8 * bore * fx.pen))
    if n_rapid:
        shots[RAPID] = (shot_range(rcal, speed(50, 1.05), 15), punch(rcal, speed(50, 1.05)) * boost)
    if count(TURRET, tops):
        shots[TURRET] = (shot_range(tcal, speed(35, 0.95), 25), punch(tcal, speed(35, 0.95)) * boost)
    if count(FIST, arms) + count(BLADE, arms):
        shots[FIST] = (0.01, 60 + 7 * H)
    far = max([x for x, _ in shots.values()] + [2.5 + 0.12 * tcal] * (ROCKETS in tops), default=0)
    pen = max([y for _, y in shots.values()], default=0)
    fire = (n_gun * cal**1.7 * 0.55 + n_how * cal**1.7 * 0.45) * ammo.score(fx) * 0.35 * tube.fire + n_rapid * rcal**1.4 * 1.1 + count(TURRET, tops) * tcal**1.5 * 0.35 + count(ROCKETS, tops) * d["tubes"] * tcal**0.9 * 0.12 + count(FLAK, tops) * d["flak"] * 0.8 + 0.7 * d["mgs"] + (count(FIST, arms) + count(BLADE, arms)) * 0.5 * H + 0.6 * H * (d["chest"] == BEAM)
    magic = d["m_engine"] + d["m_guns"] + d["m_armour"]
    # the same scale as tanks and walkers, but it carries on past 100: a Detriment is worth a good many tanks
    power = 0.5 * (12 * (fire * (0.4 + 0.6 * steady) * (1.15 if d["stab"] else 1)) ** 0.62 + 2.2 * (fr + sd) ** 0.62 + 2.2 * total**0.42 + 0.5 * kmh) * 3 ** (magic / 3) * (1 + 0.05 * d["radio"] + 0.03 * d["night"])
    bad, warn = [], []
    if total > capacity:
        fix = "Thicker legs would help." if by_leg < by_mud else "Give it bigger feet."
        bad.append(f"Too heavy by {total - capacity:,.0f} tonnes: {'the leg it stands on would buckle' if by_leg < by_mud else 'the ground gives way under its feet'}. {fix}")
    if s["hip"] * 2 < s["foot"] * 0.96:
        bad.append("The feet would tread on each other. Make them narrower, or the body bulkier.")
    if t > W * 0.55:
        bad.append("The legs are too thick for the body. Make it bulkier.")
    room = vol * 0.62 - engines * 0.40 - d["fuel"] * 1.1 - load * 0.35 - weapons * 0.05
    if room < d["crew"] * 1.1:
        bad.append(f"Not enough room inside for {d['crew']} crew, the engines and the ammunition.")
    grip = H * 0.056 * d["bulk"] / 100  # how fat a gun an arm can hold
    fat = cal / 100 * 2.4 * d["guns"] ** 0.7
    if n_gun + n_how and fat > grip * 2:
        bad.append("Those guns are too big for its arms. Use a smaller calibre or fewer barrels.")
    if n_gun and cal * d["barrel"] / 100 > H * 0.62:
        bad.append("The gun barrels are too long: they would hit the ground. Shorten them.")
    if count(TURRET, tops) + count(ROCKETS, tops) and tcal / 100 > H * 0.0125:
        bad.append("The shoulder weapons are too big for its shoulders.")
    if v < 0.55:
        bad.append("The engine can hardly move it. It needs more power.")
    if n_gun + n_how:
        ammo.shell_faults(d, bad)
        kick = max(1, d["guns"]) * shell * 1000 * v0[GUN if n_gun else HOW] / (total * 1000) * tube.kick
        if kick > 0.09 * math.sqrt(H):
            warn.append("Firing the big guns while it walks could tip it over. It has to stop and brace first.")
    if steady < 0.999:
        warn.append(f"It runs hot: it can only fire about {steady * 100:.0f}% of the time. Add cooling." if steady > 0.35 else "It overheats almost at once. It needs far more cooling.")
    if v_power < v_swing * 0.97:
        warn.append("The engine is what holds it back. More power would let it take full strides.")
    if pressure > 25:
        warn.append("Soft ground swallows its feet. It needs rock, hard fields or a prepared road.")
    if all(x == NOTHING for x in arms + tops) and d["chest"] == NOTHING and not d["mgs"]:
        warn.append("It has nothing to fight with except its feet.")
    if not d["mgs"] and d["chest"] != "Machine guns" and FLAME not in arms:
        warn.append("Nothing keeps infantry away from its ankles. Add machine guns, or send soldiers with it.")
    if d["legarm"] < d["side"] * 0.5:
        warn.append("The legs are the weak spot. One good hit in a knee and it goes down.")
    if d["crew"] < 1 + total / 260 + sum(x != NOTHING for x in arms + tops) * 0.5:
        warn.append("Too few crew to walk, load and aim at the same time.")
    if FLAK not in tops and H > 20:
        warn.append("Bombers will come for something this size. It needs fighters or anti-aircraft guns nearby.")
    if d["sealed"]:
        warn.append("Sealed inside, the crew have a few hours of air. The filters still turn radioactive.")
    kind = "Scout strider" if total < 45 else "Line strider" if total < 150 else "Heavy strider" if total < 600 else "Battle strider" if total < 2500 else "Detriment"
    hours = weapons * 1500 * d["m_guns"] + (engines + legs) * 3000 * d["m_engine"] + (armour + legplate) * 900 * d["m_armour"]
    heat = f"Heat: makes {hot:,.0f}, gets rid of {cold:,.0f}. " + ("It can fire without stopping." if steady >= 0.999 else f"It can fire {steady * 100:.0f}% of the time.")
    reaches = ", ".join(f"{tidy(k)} {a:.1f} km" for k, (a, _) in shots.items() if k != FIST)
    return dict(ok=not bad, bad=bad, warn=warn, parts=parts, capacity=capacity, total=total, spare=capacity - total, type=kind, kmh=kmh, reach=1e6 if reach is None else reach, cycle=cycle, stride=stride / 2, beat=cycle / 2, pressure=pressure, steady=steady, hot=hot, cold=cold,
        proof=proof, shots=shots, far=far, pen=pen, power=power, hours=hours, years=mage_time(hours, d["mages"]), months=3 + total**0.7 / 6, size=s, n=dict(gun=n_gun, how=n_how, rapid=n_rapid), rcal=rcal, fx=fx, tall=H, cannons=n_gun + n_how, rate=rate(cal, not n_gun),
        hints={"Engine": heat, "Arms": f"Reach: {reaches}." if reaches else "No guns on the arms.", "Ammo": ammo.shell_note(fx) if n_gun + n_how else "No big guns to load."},
        cost=(frame * 1.5 + (legs + legplate) * 4 + engines * 6 + armour * 1.9 + weapons * 5 + tech * 4) * 1.25)


def heat_text(r):
    return "Runs cool" if r["hot"] < 0.7 * r["cold"] else "Under control" if r["steady"] >= 0.999 else f"Fires {r['steady'] * 100:.0f}%"


def stats(d, r, money, imbue):
    return [("Weight", f"{r['total']:,.0f} t"), ("Crew", f"{d['crew']}"), ("Walking speed", f"{r['kmh']:.1f} km/h"), ("One step", f"{r['stride']:.1f} m in {r['beat']:.1f} s"),
            ("Guns reach", f"{r['far']:.1f} km" if r["far"] else "No guns"), ("Armour beaten up close", f"{r['pen']:.0f} mm" if r["pen"] else "None"), ("Safe against", r["proof"]), ("Heat", heat_text(r)),
            ("Range", "Unlimited" if r["reach"] >= 1e6 else f"{r['reach']:,.0f} km"), ("Build time and cost", money(r["cost"])), ("Imbuing time", imbue(r)), ("Combat rating", f"{r['power']:.0f}")]


def arm_text(d, r, what):
    many = {1: "", 2: "twin ", 3: "triple "}[d["guns"]]
    return {GUN: f"{many}{d['gun']:g} cm long gun{'s' * (d['guns'] > 1)}", HOW: f"{many}{d['gun']:g} cm siege howitzer{'s' * (d['guns'] > 1)}", RAPID: f"{many}{r['rcal']:g} cm rapid-fire gun{'s' * (d['guns'] > 1)}"}.get(what, tidy(what))


def top_text(d, what):
    return {TURRET: f"a {d['topcal']:g} cm gun turret", ROCKETS: f"{d['tubes']} rockets of {d['topcal']:g} cm", FLAK: f"{d['flak']} anti-aircraft guns", LIGHT: "a searchlight"}.get(what, "nothing")


def card(d, r):
    chest = "" if d["chest"] == NOTHING else f"**Chest:** {tidy(d['chest'])}  "
    out = [f"**Height:** {d['tall']:g} m  ", f"**Right arm:** {arm_text(d, r, d['right'])}  ", f"**Left arm:** {arm_text(d, r, d['left'])}  ", f"**Shoulders:** {top_text(d, d['top1'])}, {top_text(d, d['top2'])}  ", chest,
           f"**Armour:** front {d['front']} mm, sides {d['side']} mm, legs {d['legarm']} mm  ", f"**Engine:** {d['hp']:,} hp, {d['drive'].lower()}  ", f"**Against infantry:** {d['mgs']} machine guns  " if d["mgs"] else ""]
    return [x for x in out if x] + (ammo.loaded(d, "shell", "shell2") if r["cannons"] else [])


# --- drawing -----------------------------------------------------------------------------------------------------
INK, DARK, STEEL, GLOW, BRASS = "#14160F", "#2F3128", "#4B4F54", "#F2B84B", "#B08A3C"


def shade(col, k):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(int(col[i : i + 2], 16) * k))) for i in (1, 3, 5))


def limb(a, b, wa, wb, col, edge=DARK):
    """A tapered plate from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-6
    x, y = -dy / n, dx / n
    return poly([(a[0] + x * wa / 2, a[1] + y * wa / 2), (b[0] + x * wb / 2, b[1] + y * wb / 2), (b[0] - x * wb / 2, b[1] - y * wb / 2), (a[0] - x * wa / 2, a[1] - y * wa / 2)], col, edge)


def gait(d, s, side, t):
    """Hip, knee, ankle and heel lift of one leg, seen from the side. The feet stay planted for most of each step."""
    leg = s["leg"]
    p = (t + (0.5 if side > 0 else 0)) % 1
    down, step = 0.64, leg * d["step"] / 100
    span = step * 2 * down
    if p < down:
        x, up = span * (0.5 - p / down), 0.0
    else:
        q = (p - down) / (1 - down)
        x, up = span * (-0.5 + (1 - math.cos(math.pi * q)) / 2), math.sin(math.pi * q) * 0.16 * leg
    sole = 0.075 * leg + 0.02 * s["H"]
    drop = 0.020 * leg * (1 - math.cos(4 * math.pi * t))  # the whole body sinks and rises as the weight lands
    hip = (0.0, leg * 0.985 - drop)
    ankle = (x, sole + up)
    a = b = (leg - sole) * 0.535
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    dist = min(math.hypot(dx, dy), (a + b) * 0.9995)
    along = dist / 2
    out = math.sqrt(max(0, a * a - along * along))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    way = 1 if d["knees"] == KNEES[0] else -1
    knee = (hip[0] + ux * along - uy * out * way, hip[1] + uy * along + ux * out * way)
    if (knee[0] - (hip[0] + ux * along)) * way < 0:
        knee = (hip[0] + ux * along + uy * out * way, hip[1] + uy * along - ux * out * way)
    return hip, knee, ankle, up


def leg_side(d, s, side, t, body, joint):
    hip, knee, ankle, up = gait(d, s, side, t)
    w, L, out = s["thick"], s["length"], []
    out.append(limb(hip, knee, w * 1.0, w * 0.80, shade(body, 0.80)))
    out.append(limb(knee, ankle, w * 0.78, w * 0.66, shade(body, 0.72)))
    ux = lambda p, q, k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    if d["legarm"]:  # greaves and thigh plates
        out.append(limb(ux(hip, knee, 0.16), ux(hip, knee, 0.86), w * 1.22, w * 1.05, body))
        out.append(limb(ux(knee, ankle, 0.14), ux(knee, ankle, 0.88), w * 1.12, w * 1.34, body))
        out.append(line([ux(knee, ankle, 0.30), ux(knee, ankle, 0.80)], shade(body, 0.7), 1.5))
    out.append(line([ux(hip, knee, 0.55), ux(knee, ankle, 0.35)], STEEL, 2))
    out += [oval(knee[0], knee[1], w * 0.56, w * 0.56, joint), oval(knee[0], knee[1], w * 0.30, w * 0.30, BRASS)]
    x, y = ankle
    sole = y - up
    base = up
    toe = 0.62 * L
    out.append(poly([(x - 0.38 * L, base), (x + toe, base), (x + toe, base + sole * 0.34), (x + 0.26 * L, base + sole * 0.95), (x - 0.24 * L, base + sole * 0.95), (x - 0.38 * L, base + sole * 0.45)], shade(body, 0.86), DARK))
    out.append(line([(x + 0.20 * L, base), (x + 0.24 * L, base + sole * 0.8)], DARK, 1))
    out.append(oval(x, y, w * 0.42, w * 0.42, joint))
    return out


def arm_side(d, r, s, what, x, y, body, near):
    """An arm from the side, hanging at the shoulder point and holding its weapon level."""
    H, out = s["H"], []
    col = body if near else shade(body, 0.62)
    w = 0.062 * H * d["bulk"] / 100
    elbow = (x - 0.035 * H, y - 0.125 * H)
    if what == NOTHING:
        return []
    out.append(limb((x, y), elbow, w * 1.0, w * 0.9, shade(col, 0.8)))
    hand = (elbow[0] + 0.12 * H, elbow[1] - 0.012 * H)
    if what in (GUN, HOW, RAPID, FLAME):
        cal = (r["rcal"] if what == RAPID else d["gun"]) / 100
        long = min(0.62 * H, cal * (50 if what == RAPID else d["barrel"]) if what != FLAME else 0.13 * H)
        tube = max(cal * 1.7, 0.017 * H)
        tip = (hand[0] + long, hand[1])
        if what == RAPID:
            out += [("thick", [(hand[0], hand[1] + k * tube * 0.8), (tip[0], tip[1] + k * tube * 0.8)], shade(STEEL, 1.0 + 0.2 * k), tube * 0.75) for k in (-1, 0, 1)]
            out.append(rect(hand[0] + long * 0.72, hand[1] - tube * 1.5, hand[0] + long * 0.80, hand[1] + tube * 1.5, DARK))
        elif what == FLAME:
            out += [poly([(hand[0], hand[1] - w * 0.3), (tip[0], tip[1] - w * 0.42), (tip[0], tip[1] + w * 0.42), (hand[0], hand[1] + w * 0.3)], STEEL, DARK), oval(tip[0], tip[1], w * 0.12, w * 0.42, "#E07B2E")]
        else:
            rows = [0] if d["guns"] == 1 else [-0.62, 0.62] if d["guns"] == 2 else [-1.1, 0, 1.1]
            for k in rows:
                yy = hand[1] + k * tube * 0.75
                out += [("thick", [(hand[0], yy), (tip[0], yy)], INK if near else DARK, tube * 0.72), ("thick", [(hand[0], yy), (hand[0] + long * 0.45, yy)], STEEL, tube * 1.0)]
                if what == GUN:
                    out.append(rect(tip[0] - 0.03 * long, yy - tube * 0.55, tip[0] + 0.01 * long, yy + tube * 0.55, DARK))
        body_l, body_h = 0.125 * H, max(w * 0.86, tube * 1.2 * d["guns"] ** 0.6)
        out.append(poly([(elbow[0] - body_l * 0.55, elbow[1] - body_h * 0.45), (elbow[0] + body_l * 0.95, hand[1] - body_h * 0.62), (elbow[0] + body_l * 1.12, hand[1] + body_h * 0.20), (elbow[0] + body_l * 0.85, hand[1] + body_h * 0.66), (elbow[0] - body_l * 0.45, elbow[1] + body_h * 0.55)], col, DARK))
        out += [oval(elbow[0] - body_l * 0.1 + j * body_l * 0.32, elbow[1] + body_h * 0.02, 0.006 * H, 0.006 * H, DARK) for j in range(3)]
    elif what == FIST:
        out.append(limb(elbow, hand, w * 1.15, w * 1.35, col))
        hx, hy = hand
        out.append(poly([(hx - 0.01 * H, hy + w * 0.85), (hx + w * 1.1, hy + w * 0.8), (hx + w * 1.35, hy + w * 0.1), (hx + w * 1.1, hy - w * 0.8), (hx - 0.01 * H, hy - w * 0.75)], STEEL, DARK))
        for k in (0.55, 0.12, -0.32):
            out += [limb((hx + w * 1.05, hy + w * k), (hx + w * 1.85, hy + w * (k - 0.12)), w * 0.36, w * 0.28, shade(STEEL, 1.25)), limb((hx + w * 1.85, hy + w * (k - 0.10)), (hx + w * 1.7, hy + w * (k - 0.55)), w * 0.28, w * 0.18, shade(STEEL, 1.1))]
    else:
        out.append(limb(elbow, hand, w * 1.05, w * 1.0, col))
        hx, hy, L = hand[0] + w * 0.2, hand[1], 0.34 * H
        blade = [(hx, hy - w * 0.35), (hx + L * 0.93, hy - w * 0.30), (hx + L, hy + w * 0.05), (hx + L * 0.93, hy + w * 0.38), (hx, hy + w * 0.35)]
        teeth = [poly([(hx + L * u, hy - w * 0.33), (hx + L * (u + 0.05), hy - w * 0.33), (hx + L * (u + 0.035), hy - w * 0.52)], "#D8D2C0") for u in (0.08 + 0.085 * j for j in range(10))]
        out += teeth + [poly(blade, STEEL, DARK), line([(hx + L * 0.08, hy), (hx + L * 0.9, hy + w * 0.04)], "#D8D2C0", 2), limb((hand[0] - w * 0.3, hand[1]), (hand[0] + w * 0.4, hand[1]), w * 1.3, w * 1.1, shade(col, 0.9))]
    out.append(oval(elbow[0], elbow[1], w * 0.40, w * 0.40, DARK))
    return out


def top_side(d, s, what, x, y, body):
    H = s["H"]
    u = 0.045 * H
    if what == TURRET:
        c = max(d["topcal"] / 100 * 1.6, 0.008 * H)
        return [("thick", [(x + u * 0.8, y + u * 0.62), (x + u * 0.8 + d["topcal"] * 0.35, y + u * 0.75)], INK, c), poly([(x - u * 1.2, y), (x + u * 1.3, y), (x + u * 1.05, y + u * 1.05), (x - u * 0.9, y + u * 1.2)], shade(body, 1.12), DARK)]
    if what == ROCKETS:
        rows = 2 if d["tubes"] <= 10 else 3 if d["tubes"] <= 20 else 4
        h = u * 1.7
        out = [poly([(x - u * 1.5, y + u * 0.1), (x + u * 1.4, y + u * 0.35), (x + u * 1.4, y + u * 0.35 + h), (x - u * 1.5, y + u * 0.1 + h)], shade(body, 0.9), DARK)]
        return out + [oval(x + u * 1.42, y + u * 0.35 + h * (j + 0.5) / rows, u * 0.10, h * 0.32 / rows, "#B5472F") for j in range(rows)] + [line([(x - u * 1.4, y + u * 0.1 + h * j / rows), (x + u * 1.35, y + u * 0.35 + h * j / rows)], DARK, 1) for j in range(1, rows)]
    if what == FLAK:
        return [poly([(x - u, y), (x + u, y), (x + u * 0.6, y + u * 0.55), (x - u * 0.6, y + u * 0.55)], shade(body, 0.9), DARK)] + [line([(x + j * u * 0.25, y + u * 0.5), (x + j * u * 0.25 + u * 1.5, y + u * 2.1)], INK, 2.5) for j in range(min(4, d["flak"]))]
    if what == LIGHT:
        return [rect(x - u * 0.15, y, x + u * 0.15, y + u * 0.5, DARK), oval(x, y + u * 0.9, u * 0.55, u * 0.55, STEEL), oval(x + u * 0.35, y + u * 0.9, u * 0.25, u * 0.48, "#F2E6A8")]
    return []


def head_side(d, x, y, u, body):
    """The head from the side, with its chin at x, y and u the size of it."""
    h, col = d["head"], shade(body, 1.15)
    if h == HEADS[1]:
        return [poly([(x - u * 0.7, y), (x + u * 0.3, y - u * 0.1), (x + u * 1.5, y + u * 0.05), (x + u * 1.55, y + u * 0.40), (x + u * 0.55, y + u * 0.95), (x - u * 0.2, y + u * 1.15), (x - u * 0.75, y + u * 0.9)], col, DARK), poly([(x + u * 0.5, y + u * 0.1), (x + u * 1.5, y + u * 0.14), (x + u * 1.3, y - u * 0.18), (x + u * 0.5, y - u * 0.15)], STEEL, DARK),
                poly([(x + u * 0.35, y + u * 0.62), (x + u * 0.75, y + u * 0.60), (x + u * 0.4, y + u * 0.75)], GLOW), poly([(x - u * 0.3, y + u * 1.1), (x - u * 0.75, y + u * 1.55), (x - u * 0.65, y + u * 0.95)], col, DARK)]
    if h == HEADS[2]:
        return [poly([(x - u * 0.7, y), (x + u * 0.75, y), (x + u * 1.0, y + u * 0.4), (x + u * 0.55, y + u * 1.0), (x - u * 0.7, y + u * 1.05)], col, DARK), poly([(x + u * 0.05, y + u * 0.35), (x + u * 0.9, y + u * 0.42), (x + u * 0.52, y + u * 0.92), (x + u * 0.05, y + u * 0.92)], "#9CC3D5", DARK), line([(x + u * 0.42, y + u * 0.38), (x + u * 0.34, y + u * 0.92)], DARK, 1)]
    if h == HEADS[3]:
        return [oval(x + u * 0.05, y + u * 0.72, u * 0.72, u * 0.58, "#E4DCC6"), poly([(x + u * 0.05, y + u * 0.5), (x + u * 0.75, y + u * 0.42), (x + u * 0.68, y), (x + u * 0.1, y + u * 0.02)], "#D8CFB6", DARK), oval(x + u * 0.42, y + u * 0.66, u * 0.17, u * 0.17, INK), oval(x + u * 0.45, y + u * 0.66, u * 0.07, u * 0.07, "#E0482E"), line([(x + u * 0.3, y + u * 0.2), (x + u * 0.7, y + u * 0.2)], INK, 1)]
    if h == HEADS[4]:
        return [("thick", [(x + u * 0.5, y + u * 0.5), (x + u * 1.7, y + u * 0.55)], INK, u * 0.13), poly([(x - u * 0.9, y), (x + u * 0.9, y), (x + u * 0.75, y + u * 0.8), (x - u * 0.7, y + u * 0.9)], col, DARK), rect(x + u * 0.2, y + u * 0.5, x + u * 0.65, y + u * 0.62, INK)]
    return [poly([(x - u * 0.7, y + u * 0.05), (x + u * 0.35, y - u * 0.15), (x + u * 0.85, y + u * 0.15), (x + u * 0.95, y + u * 0.65), (x + u * 0.5, y + u * 1.15), (x - u * 0.45, y + u * 1.2), (x - u * 0.8, y + u * 0.7)], col, DARK), poly([(x + u * 0.35, y + u * 0.62), (x + u * 0.95, y + u * 0.56), (x + u * 0.95, y + u * 0.70), (x + u * 0.35, y + u * 0.76)], GLOW),
            poly([(x - u * 0.5, y + u * 1.15), (x + u * 0.25, y + u * 1.2), (x - u * 0.2, y + u * 1.65), (x - u * 0.8, y + u * 1.35)], "#8C2F24", DARK), *[line([(x + u * (0.45 + 0.13 * j), y - u * 0.02), (x + u * (0.5 + 0.13 * j), y + u * 0.42)], DARK, 1) for j in range(3)]]


def views(d, r):
    nat = NATIONS[d["nation"]]
    body, s, t = nat["army"], r["size"], d["pose"] / 100
    H, W, D, trunk, leg, u = s["H"], s["wide"], s["deep"], s["trunk"], s["leg"], 0.062 * s["H"]
    light, far, joint = shade(body, 1.16), shade(body, 0.60), shade(body, 0.42)
    sink = 0.020 * leg * (1 - math.cos(4 * math.pi * t))
    base = leg * 0.96 - sink
    top = base + trunk
    # --- side ---
    reach = max([0.17 * H + min(0.62 * H, d["gun"] / 100 * d["barrel"]) if x in (GUN, HOW) else 0.48 * H if x == BLADE else 0.26 * H for x in (d["right"], d["left"])])
    lo, hi = -max(D * 0.75, leg * d["step"] / 100 * 0.75 + s["length"] * 0.45) - 0.02 * H, max(reach, D * 0.8, leg * d["step"] / 100 * 0.75 + s["length"] * 0.7) + 0.02 * H
    a = [("frame", [(lo, 0), (hi, H * 1.03)])]
    front = 1 if s["kind"] != 1 else 0.86
    lean = {0: 0.10, 1: 0.02, 2: 0.0}[s["kind"]] * H
    sx, sy = lean * 0.45, base + trunk * (0.80 if s["kind"] != 2 else 0.60)
    a += arm_side(d, r, s, d["left"], sx, sy, body, False)
    a += leg_side(d, s, 1, t, far, shade(joint, 0.8))
    a.append(poly([(-D * 0.30, base - 0.03 * H), (D * 0.32, base - 0.03 * H), (D * 0.40, base + trunk * 0.16), (-D * 0.38, base + trunk * 0.16)], shade(body, 0.7), DARK))
    y = lambda k: base + trunk * k
    if s["kind"] == 2:
        hull = [(-D * 0.52, y(0.16)), (D * 0.40, y(0.10)), (D * 0.58, y(0.34)), (D * 0.50, y(0.72)), (D * 0.28, y(0.98)), (-D * 0.42, y(1.0)), (-D * 0.60, y(0.66))]
    elif s["kind"] == 1:
        hull = [(-D * 0.36, y(0.10)), (D * 0.34, y(0.10)), (D * 0.52, y(0.52)), (D * 0.46, y(0.90)), (D * 0.10, y(1.0)), (-D * 0.40, y(0.98)), (-D * 0.52, y(0.60))]
    else:  # hunched: a great curved back above a low head
        hull = [(-D * 0.36, y(0.10)), (D * 0.32, y(0.08)), (D * 0.62, y(0.44)), (D * 0.66, y(0.74)), (D * 0.36, y(0.94)), (-D * 0.10, y(1.06)), (-D * 0.46, y(0.98)), (-D * 0.62, y(0.62))]
    back = -D * 0.50
    if d["drive"].startswith(("Steam", "Diesel", "Petrol")):  # funnels
        a += [("thick", [(back + j * 0.030 * H, y(0.62)), (back - 0.028 * H + j * 0.030 * H, y(1.0) + 0.055 * H)], shade(STEEL, 0.9 + 0.15 * j), 0.019 * H) for j in range(2)]
    else:
        a.append(oval(back, y(0.58), 0.05 * H, 0.09 * H, "#7FA08A", DARK))
    a.append(poly(hull, body, DARK))
    a += [line([(hull[-1][0], y(0.60)), (hull[2][0], y(0.42))], shade(body, 0.7), 1.5), line([(-D * 0.40, y(0.30)), (D * 0.44, y(0.28))], shade(body, 0.7), 1.5)]
    a += [line([(-D * 0.46 + j * 0.018 * H, y(0.66)), (-D * 0.42 + j * 0.018 * H, y(0.86))], DARK, 1.5) for j in range(4)]  # cooling vents
    hy = {0: y(0.70), 1: y(1.0) - 0.01 * H, 2: y(0.94)}[s["kind"]]
    hx = {0: D * 0.62, 1: D * 0.12, 2: D * 0.10 if d["head"] == HEADS[4] else D * 0.42}[s["kind"]]
    a += head_side(d, hx, hy - (0.4 * u if s["kind"] == 2 and d["head"] != HEADS[4] else 0), u, body)
    if d["chest"] != NOTHING:
        cx, cy = D * 0.52 * front, y(0.40)
        a.append(oval(cx, cy, 0.016 * H, 0.032 * H, STEEL, DARK))
        a.append(oval(cx + 0.008 * H, cy, 0.008 * H, 0.020 * H, {BEAM: "#9BE07A", FLAME: "#E07B2E"}.get(d["chest"], INK)))
        if d["chest"] == "Machine guns":
            a += [line([(cx, cy + k * 0.012 * H), (cx + 0.05 * H, cy + k * 0.012 * H)], INK, 2) for k in (-1, 1)]
    for j in range(min(4, d["mgs"])):
        x0 = -D * 0.25 + j * D * 0.17
        a.append(line([(x0, y(0.20)), (x0 + D * 0.10, y(0.19))], INK, 2))
    a += leg_side(d, s, -1, t, body, joint)
    # the hip plate hangs over the near leg
    a.append(poly([(-D * 0.24, y(0.17)), (D * 0.26, y(0.17)), (D * 0.22, y(-0.06)), (0, y(-0.13)), (-D * 0.20, y(-0.06))], light, DARK))
    if d["banner"]:
        bw = 0.075 * H
        a += [poly([(-bw / 2, y(0.10)), (bw / 2, y(0.10)), (bw / 2, y(-0.22)), (0, y(-0.30)), (-bw / 2, y(-0.22))], "#EFE7D3", DARK)] + roundel(0, y(-0.08), bw * 0.34, nat["roundel"])
    a += arm_side(d, r, s, d["right"], sx, sy, body, True)
    pw, ph = 0.105 * H * d["bulk"] / 100, 0.115 * H
    px, py = sx, sy + 0.02 * H
    a += top_side(d, s, d["top1"], px, py + ph * 0.62, body)
    a.append(poly([(px - pw, py - ph * 0.42), (px - pw * 0.92, py + ph * 0.28), (px - pw * 0.42, py + ph * 0.70), (px + pw * 0.42, py + ph * 0.70), (px + pw * 0.92, py + ph * 0.28), (px + pw, py - ph * 0.42), (px + pw * 0.5, py - ph * 0.62), (px - pw * 0.5, py - ph * 0.62)], light, DARK))
    a.append(line([(px - pw * 0.88, py - ph * 0.30), (px - pw * 0.42, py - ph * 0.48), (px + pw * 0.42, py - ph * 0.48), (px + pw * 0.88, py - ph * 0.30)], BRASS, 2.5))
    a += roundel(px, py + ph * 0.10, ph * 0.34, nat["roundel"])
    if d["chapel"]:
        a += [rect(px - pw * 0.8 + j * pw * 0.4, py + ph * 0.62, px - pw * 0.8 + j * pw * 0.4 + pw * 0.22, py + ph * 0.88, light) for j in range(5)]
    if d["spikes"]:
        a += [poly([(px - pw * 0.7 + j * pw * 0.45, py + ph * 0.55), (px - pw * 0.55 + j * pw * 0.45, py + ph * 1.05), (px - pw * 0.4 + j * pw * 0.45, py + ph * 0.6)], "#D8D2C0", DARK) for j in range(4)]
    if d["radio"]:
        a.append(line([(-D * 0.30, y(0.96)), (-D * 0.34, min(H * 1.02, y(1.0) + 0.13 * H))], DARK, 1.5))
    if d["smoke"]:
        a += [line([(-D * 0.10 + j * 0.02 * H, y(0.92)), (-D * 0.08 + j * 0.02 * H, y(1.0) + 0.02 * H)], STEEL, 4) for j in range(3)]
    a += person(lo - 1.0, 0)

    # --- front ---
    hip, w = s["hip"], s["thick"]
    sway = 0.012 * H * math.sin(2 * math.pi * t)
    wide_arm = 0.062 * H * d["bulk"] / 100
    out = W * 0.5 + 0.055 * H
    f = [("frame", [(-out - 0.10 * H, 0), (out + 0.10 * H, H * 1.03)])]
    for side in (1, -1):  # its right side is on our left
        _, _, ankle, up = gait(d, s, side, t)
        fx, col = side * hip * 1.06, body
        hx_, kn = side * hip + sway, (fx + sway * 0.5 + side * 0.012 * H, base * 0.53 + up * 0.55)
        f += [limb((hx_, base), kn, w * 1.0, w * 0.84, shade(col, 0.78)), limb(kn, (fx, ankle[1]), w * 0.8, w * 0.7, shade(col, 0.72))]
        if d["legarm"]:
            f += [limb((hx_, base * 0.93), (kn[0], kn[1] + w * 0.4), w * 1.22, w * 1.08, col), limb((kn[0], kn[1] - w * 0.35), (fx, up + leg * 0.10), w * 1.10, w * 1.42, col), line([(kn[0], kn[1] - w * 0.6), (fx, up + leg * 0.13)], shade(col, 0.7), 1.5)]
        f += [poly([(kn[0] - w * 0.58, kn[1] + w * 0.32), (kn[0], kn[1] + w * 0.62), (kn[0] + w * 0.58, kn[1] + w * 0.32), (kn[0] + w * 0.36, kn[1] - w * 0.55), (kn[0] - w * 0.36, kn[1] - w * 0.55)], light, DARK)]
        fw, sole = s["foot"] / 2, 0.075 * leg + 0.02 * H
        f.append(poly([(fx - fw, up), (fx + fw, up), (fx + fw * 0.86, up + sole * 0.45), (fx + fw * 0.45, up + sole), (fx - fw * 0.45, up + sole), (fx - fw * 0.86, up + sole * 0.45)], shade(col, 0.88), DARK))
        f += [line([(fx + k * fw * 0.33, up), (fx + k * fw * 0.26, up + sole * 0.6)], DARK, 1.5) for k in (-1, 1)]
    X = lambda k: sway + W * k
    f.append(poly([(X(-0.34), base - 0.02 * H), (X(0.34), base - 0.02 * H), (X(0.30), y(0.16)), (X(-0.30), y(0.16))], shade(body, 0.7), DARK))
    if s["kind"] == 2:
        chest = [(X(-0.40), y(0.14)), (X(0.40), y(0.14)), (X(0.50), y(0.40)), (X(0.46), y(0.86)), (X(0.30), y(1.0)), (X(-0.30), y(1.0)), (X(-0.46), y(0.86)), (X(-0.50), y(0.40))]
    elif s["kind"] == 1:
        chest = [(X(-0.27), y(0.12)), (X(0.27), y(0.12)), (X(0.34), y(0.34)), (X(0.50), y(0.62)), (X(0.46), y(0.94)), (X(0.16), y(1.0)), (X(-0.16), y(1.0)), (X(-0.46), y(0.94)), (X(-0.50), y(0.62)), (X(-0.34), y(0.34))]
    else:
        chest = [(X(-0.28), y(0.10)), (X(0.28), y(0.10)), (X(0.44), y(0.40)), (X(0.52), y(0.72)), (X(0.38), y(0.98)), (X(0.0), y(1.06)), (X(-0.38), y(0.98)), (X(-0.52), y(0.72)), (X(-0.44), y(0.40))]
    if d["drive"].startswith(("Steam", "Diesel", "Petrol")):
        f += [("thick", [(X(k), y(0.7)), (X(k * 1.06), y(1.0) + 0.055 * H)], STEEL, 0.019 * H) for k in (-0.30, -0.20, 0.20, 0.30)]
    f.append(poly(chest, body, DARK))
    f += [poly([(X(-0.22), y(0.16)), (X(0.22), y(0.16)), (X(0.30), y(0.50)), (X(0.0), y(0.60)), (X(-0.30), y(0.50))], light, DARK), line([(X(0), y(0.16)), (X(0), y(0.34))], shade(body, 0.7), 1.5)]
    f += [line([(X(k * 0.20), y(0.20 + 0.05 * j)), (X(k * 0.10), y(0.20 + 0.05 * j))], DARK, 1.5) for j in range(3) for k in (-1, 1)]
    if d["chest"] != NOTHING:
        f += [oval(X(0), y(0.42), 0.030 * H, 0.030 * H, STEEL, DARK), oval(X(0), y(0.42), 0.019 * H, 0.019 * H, {BEAM: "#9BE07A", FLAME: "#E07B2E"}.get(d["chest"], INK))]
        if d["chest"] == BEAM:
            f.append(oval(X(0), y(0.42), 0.009 * H, 0.009 * H, "#F3FBE6"))
    for i in range(d["mgs"]):
        k = (i + 0.5) / d["mgs"] * 2 - 1
        f.append(oval(X(0.36 * k), y(0.12), 0.005 * H, 0.005 * H, INK))
    skirt = 0.16 * W
    for k in (-1, 1):
        f.append(poly([(X(0.10 * k), y(0.14)), (X(0.42 * k), y(0.14)), (X(0.44 * k), y(-0.04)), (X(0.26 * k), y(-0.12)), (X(0.12 * k), y(-0.04))], light, DARK))
    if d["banner"]:
        f += [poly([(X(0) - skirt * 0.62, y(0.14)), (X(0) + skirt * 0.62, y(0.14)), (X(0) + skirt * 0.62, y(-0.26)), (X(0), y(-0.36)), (X(0) - skirt * 0.62, y(-0.26))], "#EFE7D3", DARK)] + roundel(X(0), y(-0.06), skirt * 0.46, nat["roundel"])
    u2 = u * 0.95
    f += head_front(d, X(0), hy - (0.1 * u if s["kind"] != 1 else 0), u2, body)
    for side, arm, up_ in ((-1, d["right"], d["top1"]), (1, d["left"], d["top2"])):
        ax, ay = side * out + sway, sy
        if arm != NOTHING:
            ey = ay - 0.125 * H
            f.append(limb((ax, ay), (ax + side * 0.012 * H, ey), wide_arm, wide_arm * 0.9, shade(body, 0.8)))
            f += arm_front(d, r, s, arm, ax + side * 0.012 * H, ey - 0.012 * H, wide_arm, body)
        f += top_front(d, s, up_, ax, sy + 0.02 * H + ph * 0.60, body)
        pw2 = 0.088 * H * d["bulk"] / 100
        q = lambda k: ax + side * pw2 * k
        z = lambda k: sy + 0.02 * H + ph * k
        f.append(poly([(q(-0.95), z(-0.30)), (q(-0.80), z(0.48)), (q(-0.20), z(0.74)), (q(0.55), z(0.56)), (q(1.0), z(0.05)), (q(1.02), z(-0.55)), (q(0.2), z(-0.62))], light, DARK))
        f.append(line([(q(-0.85), z(-0.22)), (q(0.2), z(-0.50)), (q(0.95), z(-0.45))], BRASS, 2.5))
        if d["chapel"]:
            f += [rect(min(q(-0.7 + j * 0.42), q(-0.48 + j * 0.42)), z(0.55), max(q(-0.7 + j * 0.42), q(-0.48 + j * 0.42)), z(0.92), light) for j in range(4)]
        if d["spikes"]:
            f += [poly([(q(-0.6 + j * 0.5), z(0.55)), (q(-0.42 + j * 0.5), z(1.05)), (q(-0.25 + j * 0.5), z(0.55))], "#D8D2C0", DARK) for j in range(3)]
        f += roundel(ax, z(0.05), ph * 0.26, nat["roundel"]) if side < 0 else flag(ax - ph * 0.42, z(0.36), ph * 0.84, d["nation"], "army", True)
    return [("Side", a, False), ("Front", f, False)]


def head_front(d, x, y, u, body):
    h, col = d["head"], shade(body, 1.15)
    both = lambda f: [f(k) for k in (-1, 1)]
    if h == HEADS[1]:
        return [poly([(x - u * 0.8, y + u * 0.5), (x - u * 0.55, y + u * 1.1), (x + u * 0.55, y + u * 1.1), (x + u * 0.8, y + u * 0.5), (x + u * 0.4, y - u * 0.1), (x - u * 0.4, y - u * 0.1)], col, DARK), *both(lambda k: poly([(x + k * u * 0.40, y + u * 1.05), (x + k * u * 0.75, y + u * 1.6), (x + k * u * 0.72, y + u * 0.8)], col, DARK)),
                *both(lambda k: poly([(x + k * u * 0.15, y + u * 0.62), (x + k * u * 0.58, y + u * 0.80), (x + k * u * 0.5, y + u * 0.60)], GLOW)), poly([(x - u * 0.34, y + u * 0.35), (x + u * 0.34, y + u * 0.35), (x + u * 0.28, y - u * 0.2), (x - u * 0.28, y - u * 0.2)], STEEL, DARK)] + [line([(x + u * k * 0.16, y - u * 0.15), (x + u * k * 0.16, y + u * 0.3)], INK, 1.5) for k in (-1, 0, 1)]
    if h == HEADS[2]:
        return [poly([(x - u * 0.8, y), (x + u * 0.8, y), (x + u * 0.9, y + u * 0.5), (x + u * 0.55, y + u * 1.05), (x - u * 0.55, y + u * 1.05), (x - u * 0.9, y + u * 0.5)], col, DARK), poly([(x - u * 0.68, y + u * 0.38), (x + u * 0.68, y + u * 0.38), (x + u * 0.46, y + u * 0.92), (x - u * 0.46, y + u * 0.92)], "#9CC3D5", DARK), *both(lambda k: line([(x + k * u * 0.22, y + u * 0.38), (x + k * u * 0.16, y + u * 0.92)], DARK, 1.5))]
    if h == HEADS[3]:
        return [oval(x, y + u * 0.72, u * 0.72, u * 0.60, "#E4DCC6"), rect(x - u * 0.40, y - u * 0.02, x + u * 0.40, y + u * 0.40, "#D8CFB6"), *both(lambda k: oval(x + k * u * 0.29, y + u * 0.68, u * 0.19, u * 0.19, INK)), *both(lambda k: oval(x + k * u * 0.29, y + u * 0.68, u * 0.07, u * 0.07, "#E0482E")), poly([(x, y + u * 0.55), (x - u * 0.09, y + u * 0.38), (x + u * 0.09, y + u * 0.38)], INK)] + [line([(x + u * 0.13 * k, y), (x + u * 0.13 * k, y + u * 0.24)], INK, 1.2) for k in (-2, -1, 0, 1, 2)]
    if h == HEADS[4]:
        return [poly([(x - u * 0.95, y), (x + u * 0.95, y), (x + u * 0.75, y + u * 0.85), (x - u * 0.75, y + u * 0.85)], col, DARK), oval(x, y + u * 0.5, u * 0.14, u * 0.14, INK), *both(lambda k: rect(x + k * u * 0.45 - u * 0.15, y + u * 0.52, x + k * u * 0.45 + u * 0.15, y + u * 0.62, INK))]
    return [poly([(x - u * 0.55, y - u * 0.1), (x + u * 0.55, y - u * 0.1), (x + u * 0.75, y + u * 0.55), (x + u * 0.5, y + u * 1.15), (x - u * 0.5, y + u * 1.15), (x - u * 0.75, y + u * 0.55)], col, DARK), poly([(x - u * 0.10, y + u * 1.1), (x + u * 0.10, y + u * 1.1), (x + u * 0.12, y + u * 1.6), (x - u * 0.12, y + u * 1.6)], "#8C2F24", DARK),
            *both(lambda k: poly([(x + k * u * 0.10, y + u * 0.58), (x + k * u * 0.62, y + u * 0.70), (x + k * u * 0.60, y + u * 0.56), (x + k * u * 0.10, y + u * 0.46)], GLOW)), *[line([(x + u * 0.14 * k, y - u * 0.02), (x + u * 0.14 * k, y + u * 0.32)], DARK, 1.5) for k in (-2, -1, 0, 1, 2)]]


def arm_front(d, r, s, what, x, y, w, body):
    """The weapon at the end of an arm, looking down the barrel."""
    H = s["H"]
    if what in (GUN, HOW, RAPID, FLAME):
        cal = (r["rcal"] if what == RAPID else d["gun"]) / 100
        tube = max(cal * 0.85, 0.0095 * H)
        h = max(w * 0.86, tube * 2.4 * d["guns"] ** 0.6)
        out = [poly([(x - w * 0.62, y - h * 0.55), (x + w * 0.62, y - h * 0.55), (x + w * 0.72, y + h * 0.1), (x + w * 0.5, y + h * 0.66), (x - w * 0.5, y + h * 0.66), (x - w * 0.72, y + h * 0.1)], body, DARK)]
        if what == RAPID:
            R = min(w * 0.30, tube * 3)
            return out + [oval(x, y, R * 1.5, R * 1.5, STEEL, DARK)] + [oval(x + R * math.cos(k * math.pi / 3), y + R * math.sin(k * math.pi / 3), R * 0.30, R * 0.30, INK) for k in range(6)]
        if what == FLAME:
            return out + [oval(x, y, w * 0.40, w * 0.40, STEEL, DARK), oval(x, y, w * 0.26, w * 0.26, "#E07B2E"), oval(x, y, w * 0.12, w * 0.12, "#F6E7A0")]
        rows = [0] if d["guns"] == 1 else [-1, 1] if d["guns"] == 2 else [-1.7, 0, 1.7]
        return out + [q for k in rows for q in (oval(x, y + k * tube * 0.95, tube, tube, STEEL, DARK), oval(x, y + k * tube * 0.95, tube * 0.58, tube * 0.58, INK))]
    if what == FIST:
        return [poly([(x - w * 0.9, y - w * 0.7), (x + w * 0.9, y - w * 0.7), (x + w * 0.95, y + w * 0.4), (x + w * 0.6, y + w * 0.9), (x - w * 0.6, y + w * 0.9), (x - w * 0.95, y + w * 0.4)], STEEL, DARK)] + [rect(x - w * 0.80 + k * w * 0.42, y - w * 0.95, x - w * 0.80 + k * w * 0.42 + w * 0.34, y + w * 0.15, shade(STEEL, 1.25)) for k in range(4)]
    return [poly([(x - w * 0.55, y - w * 0.5), (x + w * 0.55, y - w * 0.5), (x + w * 0.5, y + w * 0.6), (x - w * 0.5, y + w * 0.6)], body, DARK), rect(x - w * 0.10, y - w * 0.62, x + w * 0.10, y + w * 0.50, "#D8D2C0"), rect(x - w * 0.20, y - w * 0.40, x + w * 0.20, y + w * 0.45, STEEL)]


def top_front(d, s, what, x, y, body):
    u = 0.045 * s["H"]
    if what == TURRET:
        return [poly([(x - u * 1.0, y), (x + u * 1.0, y), (x + u * 0.8, y + u * 1.1), (x - u * 0.8, y + u * 1.1)], shade(body, 1.12), DARK), oval(x, y + u * 0.6, max(u * 0.12, d["topcal"] / 100), max(u * 0.12, d["topcal"] / 100), INK)]
    if what == ROCKETS:
        rows = 2 if d["tubes"] <= 10 else 3 if d["tubes"] <= 20 else 4
        cols = -(-d["tubes"] // rows)
        w, h = u * 1.35, u * 1.7
        return [poly([(x - w, y + u * 0.2), (x + w, y + u * 0.2), (x + w, y + u * 0.2 + h), (x - w, y + u * 0.2 + h)], shade(body, 0.9), DARK)] + [oval(x - w + 2 * w * (c + 0.5) / cols, y + u * 0.2 + h * (j + 0.5) / rows, min(w * 0.72 / cols, h * 0.36 / rows), min(w * 0.72 / cols, h * 0.36 / rows), "#B5472F") for j in range(rows) for c in range(cols) if j * cols + c < d["tubes"]]
    if what == FLAK:
        n = min(4, d["flak"])
        return [poly([(x - u, y), (x + u, y), (x + u * 0.6, y + u * 0.55), (x - u * 0.6, y + u * 0.55)], shade(body, 0.9), DARK)] + [line([(x + (k - (n - 1) / 2) * u * 0.4, y + u * 0.5), (x + (k - (n - 1) / 2) * u * 0.45, y + u * 2.1)], INK, 2.5) for k in range(n)]
    if what == LIGHT:
        return [rect(x - u * 0.15, y, x + u * 0.15, y + u * 0.5, DARK), oval(x, y + u * 0.9, u * 0.6, u * 0.6, STEEL), oval(x, y + u * 0.9, u * 0.46, u * 0.46, "#F2E6A8")]
    return []
